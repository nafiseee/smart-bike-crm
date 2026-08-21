# services/smart_search.py

import os
import json
import re
import logging
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi
from nltk.stem.snowball import SnowballStemmer
import pandas as pd
import difflib
# НАШИ ТЯЖЕЛОВЕСЫ ДЛЯ ГИБРИДНОГО ПОИСКА
import torch
from sentence_transformers import SentenceTransformer, util
from config import HF_MODEL_ID, LOCAL_MODEL_DIR
logger = logging.getLogger("BOT_APP")
stemmer = SnowballStemmer("russian")

logger.debug("\n" + "="*60)
logger.debug("[SMART SEARCH] ЗАГРУЗКА И ДИАГНОСТИКА БАЗЫ ДАННЫХ (ГИБРИДНЫЙ МОД)")
logger.debug("="*60)

# =====================================================================
# зазрузка базы json
# =====================================================================
def _load_json_kb(filename: str) -> Dict[str, Any]:
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "ml_recommendation", filename))
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            logger.debug(f"[JSON] Загружен {filename} ({len(data)} записей)")
            return data
    logger.debug(f"[JSON] Файл не найден: {path}")
    return {}

ML_BRAINS = {
    "Электро": _load_json_kb("electro_recommendations.json"),
    "Механика": _load_json_kb("mechanical_recommendations.json")
}
WORK_SYNONYMS = _load_json_kb("works_synonyms.json")

# =====================================================================
# загрузка экселей
# =====================================================================
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


DF_FILE = "df_prod.xlsx" if os.path.exists("df_prod.xlsx") else "df.xlsx"
SPARES_FILE = "spares_prod.xlsx" if os.path.exists("spares_prod.xlsx") else "spares.xlsx"

DF_PATH = os.path.join(BASE_DIR, DF_FILE)
SPARES_PATH = os.path.join(BASE_DIR, "SPARES_FILE")
# ЗАГРУЗКА РАБОТ df.xlsx
try:
    df_raw = pd.read_excel(DF_PATH, header=None)
    cols_count = df_raw.shape[1]
    
    if cols_count >= 5:
        df_raw.columns = ["works", "time", "type", "sale", "group"][:cols_count] + list(df_raw.columns[5:])
        df = df_raw[["works", "time", "type", "sale", "group"]].dropna(subset=["works"]).copy()
    else:
        raise ValueError(f"Неожиданное число колонок: {cols_count}")

    df["works"] = df["works"].astype(str).str.strip()
    df["type"] = df["type"].astype(str).str.strip()
    logger.debug(f"[EXCEL] База РАБОТ загружена (df.xlsx). В индексе: {len(df)} строк.")

except Exception as e:
    logger.debug(f"[EXCEL ERROR] Ошибка чтения df.xlsx: {e}. Читаем works_norm.xlsx...")
    try:
        df = pd.read_excel("works_norm.xlsx", names=["works", "time", "type", "sale", "group"])
        df["works"] = df["works"].astype(str).str.strip()
        df["type"] = df["type"].astype(str).str.strip()
        logger.debug(f"[EXCEL] Загружен works_norm.xlsx. Работ: {len(df)}")
    except Exception:
        df = pd.DataFrame(columns=["works", "time", "type", "sale", "group"])
        logger.debug("[EXCEL CRITICAL] База работ пуста! Поиск работать не будет.")

#ЗАГРУЗКА ЗАПЧАСТЕЙ spares.xlsx
try:
    spares_raw = pd.read_excel(SPARES_PATH, header=None)
    if spares_raw.shape[1] >= 3:
        spares_raw = spares_raw.iloc[:, :3]
        spares_raw.columns = ["spares", "type", "group"]
        df_spares = spares_raw.dropna(subset=["spares"]).copy()
        
        df_spares["type"] = df_spares["type"].fillna("Электро").astype(str).str.strip()
        df_spares["type"] = df_spares["type"].replace({"nan": "Электро", "Акб": "АКБ", "акб": "АКБ"})
        
        logger.debug(f"[EXCEL] База ЗАПЧАСТЕЙ загружена (spares.xlsx). Запчастей: {len(df_spares)}")
    else:
        logger.debug("[EXCEL ERROR] В spares.xlsx меньше 3 колонок.")
        df_spares = pd.DataFrame(columns=["spares", "type", "group"])
except Exception as e:
    logger.debug(f"[EXCEL ERROR] Ошибка чтения spares.xlsx: {e}")
    df_spares = pd.DataFrame(columns=["spares", "type", "group"])


# =====================================================================
# сборка рекомендаций
# =====================================================================
extracted_spares = []
for b_type, brain in ML_BRAINS.items():
    for work_name, hints in brain.items():
        for h in hints:
            if "spare" in h and h["spare"]:
                extracted_spares.append({"spares": str(h["spare"]).strip(), "type": b_type, "group": "ML"})

if extracted_spares:
    df_ml_spares = pd.DataFrame(extracted_spares).drop_duplicates(subset=["spares", "type"])
    df_spares = pd.concat([df_spares, df_ml_spares], ignore_index=True)
    logger.debug(f"[SPARES] Склад дополнен ML-рекомендациями. Итого уникальных наименований: {len(df_spares)}")

from utils.nlp_config import (
    SPACE_STOP_WORDS, 
    SOLO_ACTIONS_BLACKLIST, 
    HEAVY_KINGS, 
    LOCATION_MODIFIERS, 
    PRE_STEM_MAP, 
    MULTI_TOKEN_EXPANDERS, 
    SPARE_LAYOUT_MAP
)

def get_stems(text_str: str, is_user_query: bool = False) -> List[str]:
    clean = re.sub(r'[^\w\s]', ' ', str(text_str).lower())
    tokens = []
    for w in clean.split():
        if w == 'то':
            tokens.append('то')
            continue
        if len(w) <= 2: 
            continue
            
        expanded_list = MULTI_TOKEN_EXPANDERS.get(w, [w])
        for sub_w in expanded_list:
            mapped = next((val for key, val in PRE_STEM_MAP.items() if sub_w.startswith(key)), None)
            s = mapped if mapped else stemmer.stem(sub_w)
            if is_user_query and s in SPACE_STOP_WORDS: continue
            tokens.append(s)
    return tokens

def _generate_ngrams(words_list: List[str], max_len: int = 4):
    ngrams = []
    n = len(words_list)
    for length in range(1, min(max_len + 1, n + 1)):
        for i in range(n - length + 1):
            ngrams.append((words_list[i : i + length], i, i + length))
    return ngrams

# =====================================================================
# 4. ебашим модель и бм25
# =====================================================================
ENGINES_MAP = {}
MASTERS_MAP = {}
BASE_TO_MAP = {}
EMBEDDINGS_MAP = {}

device = "cuda" if torch.cuda.is_available() else "cpu"

logger.debug("\n[E5] Поиск и загрузка весов нейросети...")

try:

    # 1. Пытаемся найти локальную папку
    if os.path.exists(LOCAL_MODEL_DIR) and os.path.isdir(LOCAL_MODEL_DIR):
        logger.debug(f"Найдена локальная модель. Загрузка из '{LOCAL_MODEL_DIR}'...")
        embed_model = SentenceTransformer(str(LOCAL_MODEL_DIR), device=device)
        
    # 2. Если папки нет, качаем/берем из кэша Hugging Face
    else:
        logger.debug(f"Локальная папка не найдена. Загрузка с Hugging Face: '{HF_MODEL_ID}'...")
        embed_model = SentenceTransformer(HF_MODEL_ID, device=device)
        
    logger.debug(f"[E5] Нейросеть успешно поднята на устройстве: {device.upper()}")
    
except Exception as e:
    logger.error(f"[E5] Ошибка загрузки модели: {e}!")
    logger.error("Бот упадет при попытке гибридного поиска.")

logger.debug("\n[E5] Построение поисковых матриц и векторизация...")

if not df.empty:
    for b_type in df["type"].unique():
        subset = df[df["type"] == b_type]["works"].unique().tolist()
        if not subset:
            continue
            
        MASTERS_MAP[b_type] = subset
        
        #tokenized_corpus = [get_stems(doc) for doc in subset]
        #ENGINES_MAP[b_type] = BM25Okapi(tokenized_corpus)
        # =========================================================
        # 🔥 ФИКС: ОБОГАЩАЕМ BM25 СИНОНИМАМИ ИЗ JSON
        # =========================================================
        tokenized_corpus = []
        for work_name in subset:
            # 1. Берем официальное название из 1С
            enriched_text = str(work_name)
            
            # 2. Подмешиваем весь сленг из works_synonyms.json (если он есть)
            syns = WORK_SYNONYMS.get(work_name)
            if syns:
                if isinstance(syns, list):
                    enriched_text += " " + " ".join(syns)
                elif isinstance(syns, str):
                    enriched_text += " " + syns
                    
            # 3. Отдаем эту "солянку" стеммеру. Теперь BM25 знает все варианты!
            tokenized_corpus.append(get_stems(enriched_text))
            
        ENGINES_MAP[b_type] = BM25Okapi(tokenized_corpus)
        # =========================================================
        passage_texts = ["passage: " + str(w) for w in subset]
        try:
            with torch.no_grad():
                EMBEDDINGS_MAP[b_type] = embed_model.encode(passage_texts, convert_to_tensor=True, show_progress_bar=False)
        except Exception as e:
            logger.error(f"Ошибка векторизации для типа {b_type}: {e}")
            
        # 3. Ищем индекс ТО для костыля
        for i, w in enumerate(subset):
            # Проверяем, есть ли работа "Техническое обслуживание"
            if "техническ" in str(w).lower() and "обслуживани" in str(w).lower():
                BASE_TO_MAP[b_type] = i
                break
                
        logger.debug(f"Векторизован тип '{b_type}': {len(subset)} работ загружено в память.")
else:
    logger.error("База работ пуста! Векторизация отменена.")

# ДЕЛИМ РЕЧЬ НА ЧАСТИ ГЫЫЫЫЫ
# =====================================================================
def _apply_speech_multipliers(works_list: List[str], raw_query: str) -> List[str]:
    if not works_list or len(works_list) > 1:
        return works_list
    q_low = " " + str(raw_query).lower() + " "
    
    # Маркеры х2
    if any(re.search(pat, q_low) for pat in [r'\b(х2|x2|2х|2x|2\s*шт|две\s*шт|два\s*шт|два\s*раз|2\s*раз|оба|обе|обоих|дважды|перед\s*и\s*зад|переднего\s*и\s*заднего)\b']):
        logger.debug(f"👯 [MULTIPLIER] Обнаружен множитель х2 в речи! Удваиваем работу: «{works_list[0]}»")
        return [works_list[0], works_list[0]]
    # Маркеры х3
    if any(re.search(pat, q_low) for pat in [r'\b(х3|x3|3х|3x|3\s*шт|три\s*шт|три\s*раз|3\s*раз)\b']):
        logger.debug(f"👯 [MULTIPLIER] Обнаружен множитель х3 в речи! Утраиваем работу: «{works_list[0]}»")
        return [works_list[0], works_list[0], works_list[0]]
    # Маркеры х4
    if any(re.search(pat, q_low) for pat in [r'\b(х4|x4|4х|4x|4\s*шт|четыре\s*шт|четыре\s*раз|4\s*раз)\b']):
        return [works_list[0]] * 4
        
    return works_list

# =====================================================================
# гибридный поиск 
# =====================================================================
def search_works_bm25(query_text: str, bike_type: str = "Электро") -> List[str]:
    logger.debug("\n" + "#"*60)
    logger.debug(f"[HYBRID SEARCH START] Запрос: «{query_text}» | Контекст: {bike_type}")
    logger.debug("#"*60)
    
    sub_df = df[df["type"] == bike_type]
    if sub_df.empty: sub_df = df
    clean_query = query_text.strip()

    exact = sub_df[sub_df["works"].astype(str).str.lower() == clean_query.lower()]
    if not exact.empty:
        match = str(exact["works"].iloc[0])
        logger.debug(f"[EXACT MATCH] Железное прямое совпадение: {match}")
        logger.debug("#"*60 + "\n")
        return _apply_speech_multipliers([match], query_text)

    final_basket = []
    
    to_idx = BASE_TO_MAP.get(bike_type)
    master = MASTERS_MAP.get(bike_type)
    #КОСТЫЛЬ ТО 
    if to_idx is not None and master:
        t = " " + clean_query.lower() + " "
        unambiguous = [
            r'техническ\w*\s+обслуживан', 
            r'тех\.?\s*обслуживан',
            r'общее\s+т\.?о\.?',
            r'обслуживан\w*\s+(электр\w*\s+)?(велосипед|велик|байк)'
        ]
        if any(re.search(pat, t) for pat in unambiguous) or re.match(r'^\s*(т\.?о\.?|обслуживание)\s*$', clean_query.lower()):
            work_to = master[to_idx]
            logger.debug(f"[TO MATCH] Сработал костыль ТО -> {work_to}")
            final_basket.append((-1, work_to))
            if len(clean_query.split()) <= 4:
                logger.debug("#"*60 + "\n")
                return _apply_speech_multipliers([work_to], query_text)

    engine = ENGINES_MAP.get(bike_type)
    works_embeddings = EMBEDDINGS_MAP.get(bike_type)

    if engine and master and works_embeddings is not None:
        stream_stems = get_stems(clean_query, is_user_query=True)
        logger.debug(f"[STEMS] Корни слов запроса: {stream_stems}")
        
        if stream_stems:
            all_ngrams = _generate_ngrams(stream_stems, max_len=4)
            
            # ИИ-БАТЧИНГ
            slice_texts = []
            valid_ngram_indices = []
            
            for idx, (stem_slice, start_idx, end_idx) in enumerate(all_ngrams):
                n_words = len(stem_slice)
                
                # Если внутри n-граммы одно и то же слово повторяется, 
                # это 100% паразитная склейка на стыке двух разных сказанных подряд работ! Убиваем:
                if len(set(stem_slice)) < n_words: continue
                
                if len(set([s for s in stem_slice if s in HEAVY_KINGS])) >= 2: continue
                if n_words == 1 and stem_slice[0] in SOLO_ACTIONS_BLACKLIST: continue
                if all(s in LOCATION_MODIFIERS for s in stem_slice): continue
                
                slice_texts.append("query: " + " ".join(stem_slice))
                valid_ngram_indices.append(idx)
            
            slice_vectors = None
            if slice_texts:
                with torch.no_grad():
                    slice_vectors = embed_model.encode(slice_texts, convert_to_tensor=True, show_progress_bar=False)

            #СКОРИНГ КАНДИДАТОВ
            candidates = []
            vector_lookup_idx = 0

            for idx, (stem_slice, start_idx, end_idx) in enumerate(all_ngrams):
                if idx not in valid_ngram_indices: continue
                n_words = len(stem_slice)
                
                bm25_scores = engine.get_scores(stem_slice)
                
                q_vec = slice_vectors[vector_lookup_idx]
                vector_lookup_idx += 1
                
                cos_scores = util.cos_sim(q_vec, works_embeddings)[0]
                e5_scores_np = cos_scores.cpu().numpy()
                
                combined_scores = (bm25_scores * 0.4) + (e5_scores_np * 5.0 * 0.6)
                best_idx = combined_scores.argmax()
                
                if best_idx == BASE_TO_MAP.get(bike_type): continue
                best_score = combined_scores[best_idx]
                
                if n_words == 4 and best_score < 2.0: continue
                if n_words == 3 and best_score < 2.2: continue
                if n_words == 2 and best_score < 2.5: continue 
                if n_words == 1 and best_score < 1.5: continue 
                
                candidates.append((best_score, best_idx, start_idx, end_idx))
                
            # --- ЭТАП 1: ФИЛЬТРАЦИЯ МАСКОЙ ---
            # ВАЖНО: Сортируем сначала по баллу (убывание), а при равных баллах — строго 
            # по порядку появления в речи (возрастание start_idx), чтобы не ломать хронологию!
            candidates.sort(key=lambda x: (-x[0], x[2]))
            used_mask = [False] * len(stream_stems)

            temporary_basket = []
            
            logger.debug(f"[HYBRID X-RAY SCORES] Кандидаты:")
            for score, idx, start, end in candidates:
                is_used = any(used_mask[i] for i in range(start, end))
                status = "❌ ПЕРЕКРЫТО" if is_used else "✅ ВЗЯТО"
                work_name = master[idx]
                logger.debug(f"   [{score:.2f}] {status} -> «{work_name}» (позиция слова: {start})")
                
                if not is_used:
                    for i in range(start, end): used_mask[i] = True
                    # Сохраняем кортеж (позиция_в_речи, работа), позволяя одинаковым работам существовать в разных частях речи!
                    temporary_basket.append((start, work_name))

            # --- ЭТАП 2: ХРОНОЛОГИЧЕСКИЙ РАЗВОРОТ ---
            all_found_items = final_basket + temporary_basket
            all_found_items.sort(key=lambda x: x[0])
            
            clean_ordered_basket = [work_name for start_pos, work_name in all_found_items]
            
            if clean_ordered_basket:
                logger.debug(f"📦 [🚀 ГИБРИДНЫЙ ИТОГ - В ПОРЯДКЕ РЕЧИ] Сборная корзина: {clean_ordered_basket}")
                logger.debug("#"*60 + "\n")
                return _apply_speech_multipliers(clean_ordered_basket, query_text)

    if final_basket:
        return _apply_speech_multipliers([work_name for _, work_name in final_basket], query_text)

    logger.debug("[FALLBACK] Включаем резервный поиск по подстроке...")
    matches = sub_df[sub_df["works"].astype(str).str.lower().str.contains(clean_query.lower(), na=False)]
    if not matches.empty:
        res = list(matches["works"].unique())[:10]
        logger.debug(f"✅ [FALLBACK MATCH] {res}")
        logger.debug("#"*60 + "\n")
        return _apply_speech_multipliers(res, query_text)

    logger.debug("❌ [FAIL] Полная слепота, совпадений нет.")
    logger.debug("#"*60 + "\n")
    return []

# =====================================================================
# поиск зч по тексту
# =====================================================================
def _normalize_spare_str(s: str) -> str:
    s = str(s).lower().strip()
    s = re.sub(r'[-_//\\]', ' ', s)
    return re.sub(r'\s+', ' ', s)

def _apply_layout_fix(text: str) -> str:
    #ПЕРЕСМОТРЕТЬ
    #меняет языки
    res = text
    for rus, eng in SPARE_LAYOUT_MAP.items():
        res = re.sub(r'\b' + rus + r'\b', eng, res)
    res = re.sub(r'№\s+(\d+)', r'№\1', res)
    visual_map = str.maketrans('мтхсроаевнк', 'mtxcpoaebhk')
    tokens = []
    for w in res.split():
        if any(c.isdigit() for c in w) and any(c.isalpha() for c in w):
            tokens.append(w.translate(visual_map))
        else:
            tokens.append(w)
    return " ".join(tokens)

def search_spares_substring(query_text: str, bike_type: str = "Электро") -> list[str]:
    logger.debug(f"\n[SPARES SEARCH] Ищем запчасть: «{query_text}» | Тип велика: {bike_type}")
    
    bt = bike_type.lower()
    if bt == "аккумулятор": 
        bt = "акб"
        
    sub_df = df_spares[df_spares["type"].str.lower() == bt]
    if sub_df.empty: 
        logger.debug(f"[SPARES WARN] Тип '{bike_type}' не найден, ищем по всему складу!")
        sub_df = df_spares
        
    raw_query = query_text.strip()
    norm_query = _normalize_spare_str(raw_query)
    fixed_query = _apply_layout_fix(norm_query)

    # 1. Прямое точное совпадение
    exact = sub_df[sub_df["spares"].astype(str).str.lower() == raw_query.lower()]
    if not exact.empty:
        match = str(exact["spares"].iloc[0])
        logger.debug(f"[SPARE EXACT] {match}")
        return [match]

    all_spares = list(sub_df["spares"].unique())
    norm_spares_map = {s: _normalize_spare_str(s) for s in all_spares}
    matched_results = []

    # 2. Поиск по пересечению слов
    for q_var in [norm_query, fixed_query]:
        q_words = q_var.split()
        if not q_words: continue
        for orig_name, norm_name in norm_spares_map.items():
            if orig_name in matched_results: continue
            if all(w in norm_name for w in q_words):
                matched_results.append(orig_name)

    # 3. Нечеткий поиск difflib
    if len(matched_results) < 3:
        logger.debug("[SPARE FUZZY] Подключаем нечеткий поиск Левенштейна...")
        norm_list = list(norm_spares_map.values())
        fuzzy_norms = difflib.get_close_matches(fixed_query, norm_list, n=8, cutoff=0.55)
        
        for orig_name, norm_name in norm_spares_map.items():
            if orig_name in matched_results: continue
            if norm_name in fuzzy_norms:
                matched_results.append(orig_name)
                if len(matched_results) >= 10: break

    res = matched_results[:10]
    logger.debug(f"[SPARES RESULT] Выдано вариантов: {len(res)} -> {res}\n")
    return res

def get_norm_time_for_work(work_name: str, bike_type: str = "Электро") -> float:
    matched = df.loc[(df["works"] == work_name) & (df["type"] == bike_type)]
    if matched.empty: matched = df.loc[df["works"] == work_name]
    return float(matched["time"].iloc[0]) if not matched.empty else 1.0

def get_ml_spares_for_works(works_list: List[str], bike_type: str = "Электро", max_spares: int = 5) -> List[str]:
    target_cache = ML_BRAINS.get(bike_type, ML_BRAINS.get("Электро", {}))
    raw_spares = []
    for w in works_list:
        for h in target_cache.get(w, []):
            if h.get("lift", 0) >= 1.8: raw_spares.append(h)
    raw_spares.sort(key=lambda x: x["lift"], reverse=True)
    unique_spares = []
    seen = set()
    for item in raw_spares:
        if item["spare"] not in seen:
            seen.add(item["spare"])
            unique_spares.append(item["spare"])
            if len(unique_spares) >= max_spares: break
    return unique_spares

def get_ml_hints_for_work(work_name: str, bike_type: str = "Электро", min_lift: float = 1.45) -> list[str]:
    active_brain = ML_BRAINS.get(bike_type, ML_BRAINS.get("Электро", {}))
    return [h["spare"] for h in active_brain.get(work_name, []) if h.get("lift", 0) >= min_lift][:5]