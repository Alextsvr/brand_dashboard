import os
import sys
import subprocess

# Получаем путь к текущей папке
base_dir = os.path.dirname(os.path.abspath(__file__))

# Формируем путь к твоему dashboard.py (или dashboard.exe при сборке)
dashboard_script = os.path.join(base_dir, "dashboard.py")

# Запускаем streamlit так, как он ожидает
subprocess.run(["streamlit", "run", dashboard_script, "--server.port", "8501"])
