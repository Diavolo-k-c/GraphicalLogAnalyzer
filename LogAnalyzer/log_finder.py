import os
from datetime import datetime

# эти папки пропускаем, там нет логов пользователя
SKIP_FOLDERS = [".git", "node_modules", "venv", ".venv", "__pycache__"]


# папки, в которых ищем логи
def get_search_folders():
    home = os.path.expanduser("~")
    folders = [os.getcwd()]  # папка самой программы
    for base in [home, os.path.join(home, "OneDrive")]:
        for name in ["Desktop", "Рабочий стол", "Downloads", "Documents", "Документы"]:
            folders.append(os.path.join(base, name))
    return folders


# проверяем, что в начале файла есть дата, которую понимает программа
def is_good_log(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            for _ in range(20):
                line = f.readline(1000)
                try:
                    datetime.strptime(line[:23], "%Y-%m-%d %H:%M:%S.%f")
                    return True
                except ValueError:
                    pass
    except (OSError, UnicodeDecodeError):
        pass
    return False


# ищем все подходящие файлы .log
def find_logs():
    found = []
    for folder in get_search_folders():
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d not in SKIP_FOLDERS]
            for name in files:
                path = os.path.join(root, name)
                if name.lower().endswith(".log") and path not in found and is_good_log(path):
                    found.append(path)
    return found
