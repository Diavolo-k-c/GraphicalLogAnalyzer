# в одну ячейку Excel помещается не больше 32767 символов
MAX_LEN = 32000


# убираем символы, которые Excel не принимает, и обрезаем длинный текст
def clean_text(text):
    result = ""
    for ch in str(text)[:MAX_LEN]:
        if ch >= " " or ch in "\n\t":
            result += ch
    return result


# сохраняем находки в файл Excel
def export_to_excel(results, file_path):
    from openpyxl import Workbook
    from openpyxl.styles import Font

    book = Workbook()
    sheet = book.active
    sheet.title = "Результаты"

    sheet.append(["Файл", "Время", "Контекст"])
    for cell in sheet[1]:
        cell.font = Font(bold=True)

    for r in results:
        sheet.append([clean_text(r["file"]), clean_text(r["time"]), clean_text(r["context"])])

    sheet.column_dimensions["A"].width = 40
    sheet.column_dimensions["B"].width = 25
    sheet.column_dimensions["C"].width = 100

    book.save(file_path)
