import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..analyzer import LogAnalyzer
from ..archiver import ARCHIVE_FOLDER, archive_session
from ..database.db_manager import DBManager
from ..excel_export import export_to_excel
from ..file_hash import get_files_hash
from ..log_finder import find_logs

# через сколько дней старый поиск уходит в архив и удаляется
DAYS_KEEP = 30


class LogAnalyzerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Graphical Log Analyzer")
        self.geometry("1100x750")

        self.bg_color = "#E0E7FF"
        self.configure(bg=self.bg_color)

        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure(".", background=self.bg_color, foreground="#000000", font=("Segoe UI", 10))

        self.style.configure("TLabelframe", background=self.bg_color, bordercolor="#A5B4FC", relief="solid",
                             borderwidth=2)
        self.style.configure("TLabelframe.Label", background=self.bg_color, foreground="#000000",
                             font=("Segoe UI", 11, "bold"))

        self.style.configure("TLabel", background=self.bg_color, foreground="#000000")

        self.style.configure("TEntry", fieldbackground="#FFFFFF", foreground="#000000", bordercolor="#A5B4FC",
                             padding=6)
        self.style.map("TEntry", fieldbackground=[("focus", "#FFFFFF")])

        self.style.configure("TButton",
                             background="#F1F5F9",
                             foreground="#000000",
                             bordercolor="#CBD5E1",
                             padding=(10, 5),
                             font=("Segoe UI", 10))
        self.style.map("TButton",
                       background=[("active", "#E2E8F0")],
                       bordercolor=[("active", "#94A3B8")])

        self.style.configure("Accent.TButton",
                             background="#008000",
                             foreground="#FFFFFF", 
                             bordercolor="#008000",
                             font=("Segoe UI", 10, "bold"))
        self.style.map("Accent.TButton",
                       background=[("active", "#006400")],
                       foreground=[("active", "#FFFFFF")],
                       bordercolor=[("active", "#006400")])

        self.style.configure("Treeview",
                             background="#FFFFFF",
                             fieldbackground="#FFFFFF",
                             foreground="#000000",
                             rowheight=28,
                             bordercolor="#A5B4FC")
        self.style.configure("Treeview.Heading",
                             background=self.bg_color,
                             foreground="#000000",
                             font=("Segoe UI", 10, "bold"),
                             padding=5)
        self.style.map("Treeview.Heading", background=[("active", "#C7D2FE")])

        self.style.map("Treeview",
                       background=[("selected", "#C7D2FE")],
                       foreground=[("selected", "#000000")])

        self.style.configure("Vertical.TScrollbar", background="#CBD5E1", bordercolor=self.bg_color,
                             arrowcolor="#000000")
        self.style.map("Vertical.TScrollbar", background=[("active", "#94A3B8")])

        self.db = DBManager()
        if not self.db.ping():
            messagebox.showerror("Ошибка БД", "Не удалось подключиться к базе данных.\n"
                                              "Проверьте настройки подключения.")
            self.destroy()
            return

        self.current_results = []  # находки, которые сейчас в таблице

        self._build_ui()
        self._auto_delete()

    def _build_ui(self):
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        search_frame = ttk.LabelFrame(main_frame, text=" ПОИСК В ЛОГАХ ", padding=15)
        search_frame.pack(fill=tk.X, pady=(0, 20))
        grid_frame = ttk.Frame(search_frame)
        grid_frame.pack(anchor="center")
        ttk.Label(grid_frame, text="Путь к файлу/папке:").grid(row=0, column=0, sticky="w", pady=8)
        self.path_var = tk.StringVar()
        ttk.Entry(grid_frame, textvariable=self.path_var, width=70).grid(row=0, column=1, padx=15, pady=8)
        # если рядом с программой есть папка logs, сразу подставляем её
        if os.path.isdir("logs"):
            self.path_var.set(os.path.abspath("logs"))
        path_frame = ttk.Frame(grid_frame)
        path_frame.grid(row=0, column=2, sticky="w")
        ttk.Button(path_frame, text="Файл...", command=self._pick_file).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(path_frame, text="Папка...", command=self._pick_folder).pack(side=tk.LEFT)
        ttk.Label(grid_frame, text="Текст для поиска:").grid(row=1, column=0, sticky="w", pady=8)
        self.text_var = tk.StringVar()
        ttk.Entry(grid_frame, textvariable=self.text_var, width=70).grid(row=1, column=1, padx=15, pady=8)
        btn_frame = ttk.Frame(grid_frame)
        btn_frame.grid(row=1, column=2, sticky="w")
        ttk.Button(btn_frame, text="Искать", style="Accent.TButton", command=self._on_search).pack(side=tk.LEFT,
                                                                                                   padx=(0, 8))
        ttk.Button(btn_frame, text="Загрузить сессии", command=self._on_load_sessions).pack(side=tk.LEFT)

        # простые кнопки: ничего вводить не нужно
        ttk.Label(grid_frame, text="Быстрый поиск:").grid(row=2, column=0, sticky="w", pady=8)
        easy_frame = ttk.Frame(grid_frame)
        easy_frame.grid(row=2, column=1, sticky="w", padx=15, pady=8)
        self.find_button = ttk.Button(easy_frame, text="Найти логи", command=self._on_find_logs)
        self.find_button.pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(easy_frame, text="Ошибки", command=lambda: self._quick_search("ERROR")).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(easy_frame, text="Предупреждения", command=lambda: self._quick_search("WARN")).pack(side=tk.LEFT)

        tools_frame = ttk.Frame(main_frame)
        tools_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(tools_frame, text="Экспорт в Excel", command=self._on_export).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(tools_frame, text="В архив", command=self._on_archive).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(tools_frame, text="Удалить поиск", command=self._on_delete).pack(side=tk.LEFT)

        self.paned = ttk.PanedWindow(main_frame, orient=tk.VERTICAL)
        self.paned.pack(fill=tk.BOTH, expand=True)

        results_frame = ttk.Frame(self.paned)
        results_container = tk.Frame(results_frame, relief="solid", borderwidth=1)
        results_container.pack(fill=tk.BOTH, expand=True)
        self.results_tree = ttk.Treeview(
            results_container, columns=("file", "time", "context"), show="headings", height=6
        )
        self.results_tree.heading("file", text="Файл")
        self.results_tree.heading("time", text="Время")
        self.results_tree.heading("context", text="Контекст")
        self.results_tree.column("file", width=200)
        self.results_tree.column("time", width=180)
        self.results_tree.column("context", width=600)
        scrollbar = ttk.Scrollbar(results_container, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscroll=scrollbar.set)
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.paned.add(results_frame, weight=3)

        sessions_frame = ttk.Frame(self.paned)
        sessions_container = tk.Frame(sessions_frame, relief="solid", borderwidth=1)
        sessions_container.pack(fill=tk.BOTH, expand=True)
        self.sessions_tree = ttk.Treeview(
            sessions_container, columns=("id", "text", "path", "created"), show="headings", height=5
        )
        for c, h, w in [("id", "ID", 60), ("text", "Текст", 200),
                        ("path", "Путь", 400), ("created", "Создана", 180)]:
            self.sessions_tree.heading(c, text=h)
            self.sessions_tree.column(c, width=w)
        self.sessions_tree.bind("<<TreeviewSelect>>", self._on_session_select)

        scrollbar_sessions = ttk.Scrollbar(sessions_container, orient=tk.VERTICAL, command=self.sessions_tree.yview)
        self.sessions_tree.configure(yscroll=scrollbar_sessions.set)
        self.sessions_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_sessions.pack(side=tk.RIGHT, fill=tk.Y)

        self.paned.add(sessions_frame, weight=1)

        self.status = tk.StringVar(value="Готово к работе")
        status_bar = tk.Label(self, textvariable=self.status,
                              background="#4338CA", foreground="#FFFFFF",
                              font=("Segoe UI", 9, "bold"), anchor="w", padx=15, pady=6)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def _pick_file(self):
        p = filedialog.askopenfilename(filetypes=[("Логи", "*.log"), ("Все файлы", "*.*")])
        if p:
            self.path_var.set(p)

    def _pick_folder(self):
        p = filedialog.askdirectory()
        if p:
            self.path_var.set(p)

    # кнопки «Ошибки» и «Предупреждения»: слово подставляется само
    def _quick_search(self, text):
        self.text_var.set(text)
        self._on_search()

    # кнопка «Найти логи»: ищем в отдельном потоке, чтобы окно не зависло
    def _on_find_logs(self):
        self.find_button.config(state="disabled")
        self.status.set("Ищу логи на компьютере... Пожалуйста, подождите.")
        threading.Thread(target=self._do_find_logs, daemon=True).start()

    def _do_find_logs(self):
        try:
            logs = find_logs()
        except Exception:
            logs = []
        self.after(0, self._show_logs, logs)

    # показываем найденные логи в отдельном окне
    def _show_logs(self, logs):
        self.find_button.config(state="normal")
        self.status.set(f"Найдено логов: {len(logs)}")
        if not logs:
            messagebox.showinfo("Логи", "Логи не найдены. Выберите файл или папку сами.")
            return

        window = tk.Toplevel(self)
        window.title("Найденные логи")
        window.geometry("800x400")
        window.configure(bg=self.bg_color)
        window.transient(self)
        ttk.Label(window, text="Выберите лог и нажмите кнопку внизу:").pack(anchor="w", padx=15, pady=10)

        buttons = ttk.Frame(window)
        buttons.pack(side=tk.BOTTOM, pady=10)

        table = ttk.Treeview(window, columns=("name", "folder"), show="headings")
        table.heading("name", text="Файл")
        table.heading("folder", text="Папка")
        table.column("name", width=250)
        table.column("folder", width=500)
        for path in logs:
            table.insert("", tk.END, values=(os.path.basename(path), os.path.dirname(path)))
        table.selection_set(table.get_children()[0])
        scrollbar = ttk.Scrollbar(window, orient=tk.VERTICAL, command=table.yview)
        table.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 15))
        table.pack(fill=tk.BOTH, expand=True, padx=(15, 0))

        def choose(whole_folder):
            sel = table.selection()
            if not sel:
                return
            path = logs[table.index(sel[0])]
            if whole_folder:
                path = os.path.dirname(path)
            self.path_var.set(path)
            self.status.set("Лог выбран. Теперь нажмите «Ошибки» или «Предупреждения».")
            window.destroy()

        ttk.Button(buttons, text="Выбрать этот файл", command=lambda: choose(False)).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons, text="Выбрать всю папку", command=lambda: choose(True)).pack(side=tk.LEFT, padx=5)

    def _on_search(self):
        path = self.path_var.get().strip()
        text = self.text_var.get().strip()
        if not path or not text:
            messagebox.showwarning("Внимание", "Укажите путь и текст поиска.\nЕсли не знаете, где логи, нажмите «Найти логи».")
            return

        self.status.set("Идет поиск... Пожалуйста, подождите.")
        threading.Thread(target=self._do_search, args=(path, text), daemon=True).start()

    def _do_search(self, path: str, text: str):
        try:
            analyzer = LogAnalyzer(path, text)
            files_hash = get_files_hash(analyzer.get_files())

            # если файлы не менялись, берём готовый результат из базы
            session_id = self.db.find_same_session(path, text, files_hash)
            if session_id:
                results = self.db.fetch_results(session_id)
                message = f"Файлы не изменились, взято из базы: {len(results)} (сессия #{session_id})"
            else:
                results = analyzer.run()
                message = f"Найдено: {len(results)}"
                if results:
                    session_id = self.db.save_results(path, text, results, files_hash)
                    message += f" | Сохранено в сессию #{session_id}"

            self.after(0, self._fill_results, results, message)
        except Exception as e:
            error_text = str(e)
            self.after(0, lambda: messagebox.showerror("Ошибка", error_text))
            self.after(0, self.status.set, "Ошибка при поиске")

    def _fill_results(self, results, message):
        self.current_results = results
        self.results_tree.delete(*self.results_tree.get_children())
        for r in results:
            self.results_tree.insert(
                "", tk.END, values=(r["file"], r["time"], r["context"])
            )
        self.status.set(message)
        if not results:
            messagebox.showinfo("Результат", "Текст не найден ни в одном файле.")

    def _on_load_sessions(self):
        try:
            sessions = self.db.fetch_sessions()
        except Exception as e:
            messagebox.showerror("БД", str(e))
            return
        self.sessions_tree.delete(*self.sessions_tree.get_children())
        for s in sessions:
            self.sessions_tree.insert(
                "", tk.END,
                values=(s["id"], s["search_text"], s["path"], s["created_at"]),
            )

    def _on_session_select(self, _event):
        sel = self.sessions_tree.selection()
        if not sel:
            return
        session_id = int(self.sessions_tree.item(sel[0], "values")[0])

        results = self.db.fetch_results(session_id)
        self._fill_results(results, f"Загружена сессия #{session_id}: {len(results)} записей")

    # номер поиска, который выбран в нижней таблице
    def _get_selected_id(self):
        sel = self.sessions_tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Нажмите «Загрузить сессии» и выберите поиск в нижней таблице.")
            return None
        return int(self.sessions_tree.item(sel[0], "values")[0])

    # очищаем таблицу находок и обновляем список поисков
    def _refresh(self, message):
        self._on_load_sessions()
        self.results_tree.delete(*self.results_tree.get_children())
        self.current_results = []
        self.status.set(message)

    # кнопка «Экспорт в Excel»
    def _on_export(self):
        if not self.current_results:
            messagebox.showwarning("Внимание", "Сначала найдите что-нибудь или выберите поиск из истории.")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile="Результаты поиска"
        )
        if not file_path:
            return
        try:
            export_to_excel(self.current_results, file_path)
            self.status.set(f"Сохранено в Excel: {file_path}")
        except ImportError:
            messagebox.showerror("Excel", "Не установлен openpyxl.\nВыполните команду: py -m pip install openpyxl")
        except OSError:
            messagebox.showerror("Excel", "Не удалось сохранить файл. Возможно, он открыт в Excel.")

    # кнопка «В архив»: сохраняем поиск в zip и убираем из базы
    def _on_archive(self):
        session_id = self._get_selected_id()
        if session_id is None:
            return
        try:
            zip_path = archive_session(self.db.fetch_session(session_id), self.db.fetch_results(session_id))
            self.db.delete_session(session_id)
            self._refresh(f"Поиск #{session_id} сохранён в архив: {zip_path}")
            messagebox.showinfo("Архив", f"Поиск сохранён в архив:\n{os.path.abspath(zip_path)}\n\nСейчас откроется папка.")
            os.startfile(ARCHIVE_FOLDER)
        except Exception as e:
            messagebox.showerror("Архив", str(e))

    # кнопка «Удалить поиск»
    def _on_delete(self):
        session_id = self._get_selected_id()
        if session_id is None:
            return
        if messagebox.askyesno("Удаление", f"Удалить поиск #{session_id} без архива?"):
            self.db.delete_session(session_id)
            self._refresh(f"Поиск #{session_id} удалён")

    # при запуске старые поиски сохраняем в архив и удаляем из базы
    def _auto_delete(self):
        try:
            old_sessions = self.db.fetch_old_sessions(DAYS_KEEP)
            for s in old_sessions:
                archive_session(s, self.db.fetch_results(s["id"]))
                self.db.delete_session(s["id"])
            if old_sessions:
                self.status.set(f"Автоудаление: {len(old_sessions)} старых поисков убрано в архив")
        except Exception as e:
            messagebox.showerror("Автоудаление", str(e))


def run():
    app = LogAnalyzerApp()
    app.mainloop()
