import time
from services.smart_search import search_works_bm25
import logging
# синтетик из дипсик поэтому  если 70%+  приемлимо
EVAL_DATASET = [
    {"query": "камеру махнуть електро", "expected": "Замена камеры/естественный износ электро", "bike_type": "Электро"},
    {"query": "настроить скорасти зад", "expected": "Настройка переключателя скоростей", "bike_type": "Механика"},
    {"query": "прокачать гидру", "expected": "Прокачка гидравлического тормоза (1 шланг)", "bike_type": "Электро"},
    {"query": "заменит калодки", "expected": "Замена тормозных колодок (естественный износ)", "bike_type": "Механика"},
    {"query": "пайка проводки", "expected": "Ремонт проводки (пайка)", "bike_type": "Электро"},
    {"query": "цепь вытянулась", "expected": "Растяжение цепи (естественный износ)", "bike_type": "Механика"},
    {"query": "кареткаподшибники махнуть", "expected": "Замена подшипников каретки", "bike_type": "Электро"},
    {"query": "восьмерку убрать", "expected": "Исправление \"восьмерки\" обода переднего/заднего колеса при откл по оси не более 2см", "bike_type": "Механика"},
    {"query": "замена ручка газа ", "expected": "Повреждение ручки газа с/без монитора, курка", "bike_type": "Электро"},
    {"query": "замена тросс скорости", "expected": "Замена троса переключения скоростей (естественный износ)", "bike_type": "Механика"},
    {"query": "поврежждение седла", "expected": "Повреждение седла", "bike_type": "Электро"},
    {"query": "вилка погнута", "expected": "Повреждение вилки", "bike_type": "Электро"},
    {"query": "педальки мертвы", "expected": "Повреждение педалей (м)", "bike_type": "Механика"},
    {"query": "подкрасить раму ржавчина", "expected": "Устранение ржавчины и визуальных дефектов (покраска)", "bike_type": "Электро"},
    {"query": "замена покрыхи", "expected": "Замена покрышки (естественный износ)", "bike_type": "Механика"},
    {"query": "повреждение контроллера", "expected": "Повреждение контроллера (залитие водой, механическое повреждение)", "bike_type": "Электро"},
    {"query": "тормозной тросик замена", "expected": "Замена тормозного троса (естественный износ)", "bike_type": "Механика"},
    {"query": "зеркало разбито", "expected": "Повреждение зеркала, за 1 шт", "bike_type": "Электро"},
    {"query": "вилку переборка", "expected": "Переборка/ настройка вилки электро", "bike_type": "Электро"},
    {"query": "датчик холла сдох", "expected": "Замена датчика холла естественный износ электро", "bike_type": "Электро"},
    {"query": "оболочка троса замена", "expected": "Замена оболочки троса (естественный износ)", "bike_type": "Механика"},
    {"query": "задн фонарь не светит", "expected": "Повреждение заднего фонаря", "bike_type": "Электро"},
    {"query": "касета хрустит", "expected": "Повреждение кассеты (м)", "bike_type": "Механика"},
    {"query": "сборка електро", "expected": "Сборка электровелосипеда", "bike_type": "Электро"},
    {"query": "рама трещина", "expected": "Повреждение рамы (м)", "bike_type": "Механика"},
    {"query": "подножка отломалась", "expected": "Повреждение подножки (м)", "bike_type": "Механика"},
    {"query": "переобувка покрышки", "expected": "Замена (переобувка) покрышек зима/лето (по сезону)", "bike_type": "Электро"},
    {"query": "рулевая люфт смазать", "expected": "Ремонт рулевой колонки (смазка/замена частей,естественный износ) электро", "bike_type": "Электро"}
]
def run_evaluation(top_k=3):

    logger = logging.getLogger("BOT_APP")
    logger.setLevel(logging.WARNING)
    print(f"{'ЗАПРОС МЕХАНИКА':<28} | {'ОЖИДАЕМЫЙ ОТВЕТ (1С)':<28} | {'СТАТУС':<20}")
    print("-" * 85)
    
    hits = 0
    total = len(EVAL_DATASET)
    start_time = time.time()
    
    for item in EVAL_DATASET:
        query = item["query"]
        expected = item["expected"]
        b_type = item["bike_type"]
        
        # Вызываем боевой пайплайн
        result_list = search_works_bm25(query, bike_type=b_type)
        top_results = result_list[:top_k]
        
        # Обрезаем длинные строки для красивого отображения в консоли
        q_print = (query[:25] + '...') if len(query) > 25 else query
        e_print = (expected[:25] + '...') if len(expected) > 25 else expected
        
        # Проверяем Recall@K
        if expected in top_results:
            hits += 1
            rank = top_results.index(expected) + 1
            status = f"✅ УСПЕХ (Топ-{rank})"
            print(f"{q_print:<28} | {e_print:<28} | {status}")
        else:
            status = f"❌ ПРОВАЛ {top_results if top_results else 'ПУСТО'}"
            print(f"{q_print:<28} | {e_print:<28} | {status}")
            
    exec_time = time.time() - start_time
    recall_metric = (hits / total) * 100
    
    print("\n" + "="*85)
    print("📊 ИТОГИ ЭВАЛЮАЦИИ (МЕТРИКИ)")
    print("="*85)
    print(f"Всего тестов:     {total}")
    print(f"Успешных находок: {hits}")
    print(f"Метрика Recall@{top_k}: {recall_metric:.1f}%")
    print(f"Время прогона:    {exec_time:.2f} сек")
    print("="*85)

if __name__ == "__main__":
    # Запускаем оценку. Ищем, попал ли правильный ответ в Топ-3
    run_evaluation(top_k=3)