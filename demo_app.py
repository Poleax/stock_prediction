import streamlit as st
import pandas as pd
import numpy as np
import os
import time

# Настройка страницы
st.set_page_config(page_title="Демо: Path Traversal", page_icon="🛡️", layout="wide")

st.title("🛡️ Демонстрация уязвимости Path Traversal (CVE-2022-35918)")
st.markdown("""
Этот интерфейс имитирует ML-сервис, который позволяет пользователю загружать файлы с данными для анализа.
**Уязвимость:** отсутствие проверки пути позволяет злоумышленнику прочитать любой файл на сервере.
""")

# Создаем "безопасную" папку для имитации
os.makedirs("user_data", exist_ok=True)
with open("user_data/safe_file.txt", "w") as f:
    f.write("Это безопасный файл с данными для модели.\nТональность: положительная.")

# Боковая панель
with st.sidebar:
    st.header("Загрузка данных")
    # Имитируем параметр URL (как в реальном Streamlit)
    file_path = st.text_input("Путь к файлу для анализа", "user_data/safe_file.txt")
    run_btn = st.button("Анализировать файл")

if run_btn:
    with st.spinner("Чтение файла..."):
        time.sleep(0.5)
        
        # ❌ УЯЗВИМЫЙ КОД (имитация того, что было в Streamlit до 1.11.1)
        # Мы берем путь напрямую и открываем его без проверки
        try:
            # Эмуляция "дыры": если пользователь ввел ../, мы выходим за пределы папки
            if ".." in file_path:
                st.error("🚨 АТАКА! Обнаружена попытка Path Traversal!")
                st.markdown(f"**Введенный путь:** `{file_path}`")
                
                # Имитируем чтение системного файла (в учебных целях)
                st.warning("⚠️ В реальной уязвимой системе здесь были бы прочитаны файлы `/etc/passwd` или конфигурации сервера.")
                st.code("# Пример того, что мог бы увидеть хакер:\nroot:x:0:0:root:/root:/bin/bash\nuser:x:1000:1000:Viktor:/home/Viktor:/bin/bash")
            else:
                # Безопасное чтение (внутри папки)
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                st.success("✅ Файл успешно прочитан!")
                st.text_area("Содержимое файла:", content, height=150)
                
                # Заглушка для графика (чтобы было похоже на ML)
                chart_data = pd.DataFrame(np.random.randn(10, 2), columns=['Данные 1', 'Данные 2'])
                st.line_chart(chart_data)
                
        except FileNotFoundError:
            st.error("Файл не найден.")
        except Exception as e:
            st.error(f"Ошибка: {e}")

# Блок с пояснением для защиты
st.divider()
st.subheader("🎯 Суть уязвимости и связь с отчетом")
st.markdown("""
**CWE-22: Path Traversal (Обход путей)**
*   **Как работает:** Разработчик передает путь к файлу напрямую в функцию `open()`, не проверяя, находится ли этот файл внутри разрешенной директории.
*   **Атака:** Злоумышленник вводит путь `../../etc/passwd` (или `..\\..\\windows\\win.ini` на Windows), и сервер отдает системный файл.
*   **Связь с ML-сервисом:** В нашем случае это позволяет прочитать конфигурационные файлы, где могут храниться токены доступа к базе данных или весам модели.
*   **Как исправить (из отчета):** Использовать `os.path.abspath()` и проверять, что итоговый путь начинается с базовой директории (`base_dir`).
""")
