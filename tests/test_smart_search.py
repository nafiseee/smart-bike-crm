import pytest
import pandas as pd
import numpy as np
import torch
from unittest.mock import patch, MagicMock

from services.smart_search import search_works_bm25

# === ФИКСТУРЫ ===
@pytest.fixture
def fake_db():
    """Фикстура: реальный DataFrame, но с синтетическими данными"""
    return pd.DataFrame({
        "works": ["Замена камеры", "Замена цепи", "Настройка тормозов"],
        "type": ["Электро", "Электро", "Электро"]
    })

@pytest.fixture
def fake_works():
    """Фикстура: список работ для маппинга"""
    return ["Замена камеры", "Замена цепи", "Настройка тормозов"]

def test_hybrid_scoring_logic(fake_db, fake_works):
    """
    Проверяем математику гибридного слияния (BM25 + E5) на замоканных весах.
    Убеждаемся, что типы данных (numpy и torch) корректно перемножаются.
    """
    # мокаем бм25
    mock_engine = MagicMock()
    mock_engine.get_scores.return_value = np.array([1.5, 12.0, 0.5])

    #  мокаем е5. вторая работа правильная
    mock_cos_sim_result = torch.tensor([[0.1, 0.95, 0.2]])

    #  Внедряем фикстуры и моки в окружение модуля smart_search
    with patch('services.smart_search.df', fake_db), \
         patch.dict('services.smart_search.MASTERS_MAP', {'Электро': fake_works}), \
         patch.dict('services.smart_search.ENGINES_MAP', {'Электро': mock_engine}), \
         patch.dict('services.smart_search.EMBEDDINGS_MAP', {'Электро': 'dummy_embeddings_tensor'}), \
         patch('services.smart_search.embed_model') as mock_embed, \
         patch('services.smart_search.util.cos_sim', return_value=mock_cos_sim_result), \
         patch('services.smart_search._generate_ngrams', return_value=[(['супер', 'цеп'], 0, 2)]):
         
         # Заглушка, чтобы код не пытался реально векторизовать строку
         mock_embed.encode.return_value = ['dummy_q_vec']
         

         result = search_works_bm25("супер цепь", bike_type="Электро")
         
         # ПРОВЕРКА РЕЗУЛЬТАТА
         # Формула в коде: (bm25 * 0.4) + (e5 * 5.0 * 0.6)
         # Ожидаемый скор для 2-го элемента: (12.0 * 0.4) + (0.95 * 3.0) = 4.8 + 2.85 = 7.65
         # 7.65 уверенно пробивает порог 2.5. Функция должна вернуть "Замена цепи".
         
         assert result == ["Замена цепи"], f"Ошибка скоринга! Ожидали 'Замена цепи', а получили {result}"