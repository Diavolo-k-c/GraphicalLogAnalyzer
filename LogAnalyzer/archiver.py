import csv
import io
import os
import zipfile

ARCHIVE_FOLDER = "archive"


# сохраняем один поиск в zip-архив, возвращаем путь к архиву
def archive_session(session, results):
    os.makedirs(ARCHIVE_FOLDER, exist_ok=True)

    # делаем таблицу csv, её можно открыть в Excel
    table = io.StringIO()
    writer = csv.writer(table, delimiter=";")
    writer.writerow(["Текст поиска", session["search_text"]])
    writer.writerow(["Путь", session["path"]])
    writer.writerow(["Дата", session["created_at"]])
    writer.writerow([])
    writer.writerow(["Файл", "Время", "Контекст"])
    for r in results:
        writer.writerow([r["file"], r["time"], r["context"]])

    # в имени файла нельзя двоеточие, поэтому меняем его
    date = session["created_at"].replace(":", "-").replace(" ", "_")
    name = f"session_{session['id']}_{date}"
    zip_path = os.path.join(ARCHIVE_FOLDER, name + ".zip")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name + ".csv", table.getvalue().encode("utf-8-sig"))
    return zip_path
