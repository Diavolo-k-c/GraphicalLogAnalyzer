import hashlib


# считаем хэш (отпечаток) одного файла
def get_file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            part = f.read(1024 * 1024)  # читаем по 1 МБ, чтобы не забить память
            if not part:
                break
            h.update(part)
    return h.hexdigest()


# считаем один общий хэш для всех файлов
def get_files_hash(files):
    h = hashlib.sha256()
    for path in sorted(files):
        h.update(path.encode("utf-8"))
        try:
            h.update(get_file_hash(path).encode("utf-8"))
        except OSError:
            pass  # файл не открывается, поиск его тоже пропустит
    return h.hexdigest()
