# LogAnalyzer/gui/app.py
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..analyzer import LogAnalyzer
from ..database.db_manager import DBManager


class LogAnalyzerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Graphical Log Analyzer")
        self.geometry("1100x750")

        # Общий яркий фон
        self.bg_color = "#E0E7FF"
        self.configure(bg=self.bg_color)

        # --- Настройка стилей ---
        self.style = ttk.Style(self)
        self.style.theme_use("clam")

        # Базовые настройки (Весь текст черный)
        self.style.configure(".", background=self.bg_color, foreground="#000000", font=("Segoe UI", 10))

        # Карточки (LabelFrame) без белой подложки под заголовком, текст черный
        self.style.configure("TLabelframe", background=self.bg_color, bordercolor="#A5B4FC", relief="solid",
                             borderwidth=2)
        self.style.configure("TLabelframe.Label", background=self.bg_color, foreground="#000000",
                             font=("Segoe UI", 11, "bold"))

        # Текстовые метки (черные, без фона)
        self.style.configure("TLabel", background=self.bg_color, foreground="#000000")

        # Поля ввода (ВОЗВРАЩАЕМ БЕЛЫЙ ФОН)
        self.style.configure("TEntry", fieldbackground="#FFFFFF", foreground="#000000", bordercolor="#A5B4FC",
                             padding=6)
        self.style.map("TEntry", fieldbackground=[("focus", "#FFFFFF")])

        # Обычные кнопки
        self.style.configure("TButton",
                             background="#F1F5F9",
                             foreground="#000000",
                             bordercolor="#CBD5E1",
                             padding=(10, 5),
                             font=("Segoe UI", 10))
        self.style.map("TButton",
                       background=[("active", "#E2E8F0")],
                       bordercolor=[("active", "#94A3B8")])

        # ВАША ЗЕЛЕНАЯ КНОПКА "Искать" (ДЕЛАЕМ ТЕКСТ БЕЛЫМ)
        self.style.configure("Accent.TButton",
                             background="#008000",
                             foreground="#FFFFFF",  # Белый текст
                             bordercolor="#008000",
                             font=("Segoe UI", 10, "bold"))
        self.style.map("Accent.TButton",
                       background=[("active", "#006400")],
                       foreground=[("active", "#FFFFFF")],  # Белый текст при нажатии
                       bordercolor=[("active", "#006400")])

        # Таблицы (Заголовки без белого фона)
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

        # Подсветка выбранной строки в таблице
        self.style.map("Treeview",
                       background=[("selected", "#C7D2FE")],
                       foreground=[("selected", "#000000")])

        # Скроллбары
        self.style.configure("Vertical.TScrollbar", background="#CBD5E1", bordercolor=self.bg_color,
                             arrowcolor="#000000")
        self.style.map("Vertical.TScrollbar", background=[("active", "#94A3B8")])

        # --- Инициализация БД ---
        self.db = DBManager()
        if not self.db.ping():
            messagebox.showerror("Ошибка БД", "Не удалось подключиться к MS SQL Server.\n"
                                              "Проверьте настройки подключения.")
            self.destroy()
            return

        self._build_ui()

    # ---------- UI ----------
    def _build_ui(self):
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 1. Верхняя панель (Карточка поиска)
        search_frame = ttk.LabelFrame(main_frame, text=" ПОИСК В ЛОГАХ ", padding=15)
        search_frame.pack(fill=tk.X, pady=(0, 20))

        grid_frame = ttk.Frame(search_frame)
        grid_frame.pack(anchor="center")

        ttk.Label(grid_frame, text="Путь к файлу/папке:").grid(row=0, column=0, sticky="w", pady=8)
        self.path_var = tk.StringVar()
        ttk.Entry(grid_frame, textvariable=self.path_var, width=70).grid(row=0, column=1, padx=15, pady=8)
        ttk.Button(grid_frame, text="Обзор...", command=self._pick_path).grid(row=0, column=2, pady=8)

        ttk.Label(grid_frame, text="Текст для поиска:").grid(row=1, column=0, sticky="w", pady=8)
        self.text_var = tk.StringVar()
        ttk.Entry(grid_frame, textvariable=self.text_var, width=70).grid(row=1, column=1, padx=15, pady=8)

        btn_frame = ttk.Frame(grid_frame)
        btn_frame.grid(row=1, column=2, sticky="e")
        ttk.Button(btn_frame, text="Искать", style="Accent.TButton", command=self._on_search).pack(side=tk.LEFT,
                                                                                                   padx=(0, 8))
        ttk.Button(btn_frame, text="Загрузить сессии", command=self._on_load_sessions).pack(side=tk.LEFT)

        # 2. Основная область (Таблицы)
        self.paned = ttk.PanedWindow(main_frame, orient=tk.VERTICAL)
        self.paned.pack(fill=tk.BOTH, expand=True)

        # Таблица результатов
        results_frame = ttk.Frame(self.paned)
        results_container = tk.Frame(results_frame, relief="solid", borderwidth=1)
        results_container.pack(fill=tk.BOTH, expand=True)

        self.results_tree = ttk.Treeview(
            results_container, columns=("file", "time", "context"), show="headings"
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

        # Таблица сессий
        sessions_frame = ttk.Frame(self.paned)
        sessions_container = tk.Frame(sessions_frame, relief="solid", borderwidth=1)
        sessions_container.pack(fill=tk.BOTH, expand=True)

        self.sessions_tree = ttk.Treeview(
            sessions_container, columns=("id", "text", "path", "created"), show="headings"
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

        # 3. Статус-бар
        self.status = tk.StringVar(value="Готово к работе")
        status_bar = tk.Label(self, textvariable=self.status,
                              background="#4338CA", foreground="#FFFFFF",
                              font=("Segoe UI", 9, "bold"), anchor="w", padx=15, pady=6)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    # ---------- Handlers ----------
    def _pick_path(self):
        p = filedialog.askopenfilename() or filedialog.askdirectory()
        if p:
            self.path_var.set(p)

    def _on_search(self):
        path = self.path_var.get().strip()
        text = self.text_var.get().strip()
        if not path or not text:
            messagebox.showwarning("Внимание", "Укажите путь и текст поиска.")
            return

        self.status.set("⏳ Идет поиск... Пожалуйста, подождите.")
        threading.Thread(target=self._do_search, args=(path, text), daemon=True).start()

    def _do_search(self, path: str, text: str):
        try:
            analyzer = LogAnalyzer(path, text)
            results = analyzer.run()

            session_id = None
            if results:
                session_id = self.db.save_results(path, text, results)

            self.after(0, self._fill_results, results, session_id)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
            self.after(0, self.status.set, "❌ Ошибка при поиске")

    def _fill_results(self, results, session_id):
        self.results_tree.delete(*self.results_tree.get_children())
        for r in results:
            self.results_tree.insert(
                "", tk.END, values=(r["file"], r["time"], r["context"])
            )
        self.status.set(
            f"✅ Найдено: {len(results)}"
            + (f" | Сохранено в сессию #{session_id}" if session_id else "")
        )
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
        self.results_tree.delete(*self.results_tree.get_children())
        for r in results:
            self.results_tree.insert(
                "", tk.END,
                values=(r["file_name"], r["log_time"], r["context"]),
            )
        self.status.set(f"📂 Загружена сессия #{session_id}: {len(results)} записей")


def run():
    app = LogAnalyzerApp()
    app.mainloop()