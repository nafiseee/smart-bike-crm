import os
import pandas as pd

DF_PROD_PATH = "df_prod.xlsx"
SPARES_PROD_PATH = "spares_prod.xlsx"


DF_OUT_PATH = "df.xlsx"
SPARES_OUT_PATH = "spares.xlsx"

def sanitize_works_db():

    if not os.path.exists(DF_PROD_PATH):
        return
        
    try:
        
        df = pd.read_excel(DF_PROD_PATH, header=None)
        
        # Колонки: 0:works, 1:time, 2:type, 3:sale, 4:group
        if df.shape[1] >= 5:
            df.iloc[:, 1] = 1.0          # Нормо-часы = 1.0
            df.iloc[:, 3] = 0.0          # Цена = 0.0
            
            # Сохраняем в НОВЫЙ файл
            df.to_excel(DF_OUT_PATH, index=False, header=False)
            print(f"✅ Успех: Очищенная база сохранена как {DF_OUT_PATH}")
        else:
            print(f"⚠️ {DF_PROD_PATH}: Неожиданный формат колонок.")
    except Exception as e:
        print(f"❌ Ошибка при обработке {DF_PROD_PATH}: {e}")

def sanitize_spares_db():
    if not os.path.exists(SPARES_PROD_PATH):
        print(f"❌ Ошибка: Боевой файл {SPARES_PROD_PATH} не найден!")
        return
        
    try:
        df_spares = pd.read_excel(SPARES_PROD_PATH, header=None)
        
        # Колонки: 0:spares, 1:type, 2:group
        if df_spares.shape[1] >= 3:
            df_spares.iloc[:, 2] = "General"  # Категория = General
            
            # Отрезаем лишние колонки
            df_spares = df_spares.iloc[:, :3] 
            
            df_spares.to_excel(SPARES_OUT_PATH, index=False, header=False)
            print(f"✅ Успех: Очищенные запчасти сохранены как {SPARES_OUT_PATH}")
        else:
            print(f"⚠️ {SPARES_PROD_PATH}: Неожиданный формат колонок.")
    except Exception as e:
        print(f"❌ Ошибка при обработке {SPARES_PROD_PATH}: {e}")

if __name__ == "__main__":
    sanitize_works_db()
    sanitize_spares_db()
    
    print("ГОТОВО! Свежие df.xlsx и spares.xlsx сгенерированы для Гитхаба.")