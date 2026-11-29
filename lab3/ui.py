import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from domain import PHYSICAL_QUANTITIES, ConversionError, convert_value


class UnitConverterApp(tk.Tk):
    MIN_WIDTH = 540
    MIN_HEIGHT = 430

    def __init__(self) -> None:
        super().__init__()
        self.title("Конвертер физических величин")
        self.geometry("640x500")
        self.minsize(self.MIN_WIDTH, self.MIN_HEIGHT)
        self.resizable(True, True)

        self._style = ttk.Style(self)
        if "clam" in self._style.theme_names():
            self._style.theme_use("clam")

        self._quantity_var = tk.StringVar(value="Длина")
        self._source_unit_var = tk.StringVar()
        self._target_unit_var = tk.StringVar()
        self._input_var = tk.StringVar(value="1")
        self._result_var = tk.StringVar(value="—")
        self._si_info_var = tk.StringVar(value="Значение в СИ: —")
        self._status_var = tk.StringVar(value="Готово к работе")

        self._build_menu()
        self._build_widgets()
        self._on_quantity_changed()

    def _build_menu(self) -> None:
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Очистить поля и историю", command=self._clear_all)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.destroy)
        menubar.add_cascade(label="Файл", menu=file_menu)

        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(
            label="Компактный размер (560×440)",
            command=lambda: self._apply_window_size(560, 440),
        )
        view_menu.add_command(
            label="Стандартный размер (640×500)",
            command=lambda: self._apply_window_size(640, 500),
        )
        view_menu.add_command(
            label="Широкий размер (820×600)",
            command=lambda: self._apply_window_size(820, 600),
        )
        view_menu.add_separator()
        view_menu.add_command(
            label="Задать размер окна вручную...",
            command=self._open_custom_size_dialog,
        )
        menubar.add_cascade(label="Вид", menu=view_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="О программе", command=self._show_about_dialog)
        menubar.add_cascade(label="Справка", menu=help_menu)

        self.config(menu=menubar)

    def _build_widgets(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        main_frame = ttk.Frame(self, padding=16)
        main_frame.grid(row=0, column=0, sticky="nsew")
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(5, weight=1)

        ttk.Label(main_frame, text="Физическая величина (размерность):").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4)
        )
        self._quantity_combo = ttk.Combobox(
            main_frame,
            textvariable=self._quantity_var,
            values=list(PHYSICAL_QUANTITIES.keys()),
            state="readonly",
        )
        self._quantity_combo.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        self._quantity_combo.bind("<<ComboboxSelected>>", self._on_quantity_changed)

        left_box = ttk.LabelFrame(main_frame, text="Исходное значение", padding=10)
        left_box.grid(row=2, column=0, sticky="nsew", padx=(0, 6), pady=(0, 12))
        left_box.columnconfigure(0, weight=1)

        self._source_combo = ttk.Combobox(
            left_box, textvariable=self._source_unit_var, state="readonly"
        )
        self._source_combo.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self._input_entry = ttk.Entry(left_box, textvariable=self._input_var, font=("Segoe UI", 11))
        self._input_entry.grid(row=1, column=0, sticky="ew")
        self._input_entry.bind("<Return>", lambda _event: self._perform_conversion())

        right_box = ttk.LabelFrame(main_frame, text="Результат конвертации", padding=10)
        right_box.grid(row=2, column=1, sticky="nsew", padx=(6, 0), pady=(0, 12))
        right_box.columnconfigure(0, weight=1)

        self._target_combo = ttk.Combobox(
            right_box, textvariable=self._target_unit_var, state="readonly"
        )
        self._target_combo.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        result_entry = ttk.Entry(
            right_box,
            textvariable=self._result_var,
            state="readonly",
            font=("Segoe UI", 11, "bold"),
        )
        result_entry.grid(row=1, column=0, sticky="ew")

        actions_frame = ttk.Frame(main_frame)
        actions_frame.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        actions_frame.columnconfigure(0, weight=2)
        actions_frame.columnconfigure(1, weight=1)
        actions_frame.columnconfigure(2, weight=1)

        ttk.Button(
            actions_frame, text="Конвертировать", command=self._perform_conversion
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(
            actions_frame, text="Поменять местами", command=self._swap_units
        ).grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(
            actions_frame, text="Копировать ответ", command=self._copy_result
        ).grid(row=0, column=2, sticky="ew", padx=(4, 0))

        ttk.Label(main_frame, textvariable=self._si_info_var, foreground="#444444").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )

        history_frame = ttk.LabelFrame(main_frame, text="Журнал операций", padding=8)
        history_frame.grid(row=5, column=0, columnspan=2, sticky="nsew")
        history_frame.columnconfigure(0, weight=1)
        history_frame.rowconfigure(0, weight=1)

        self._history_list = tk.Listbox(history_frame, height=6)
        self._history_list.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(
            history_frame, orient="vertical", command=self._history_list.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._history_list.config(yscrollcommand=scrollbar.set)

        status_bar = ttk.Label(
            self, textvariable=self._status_var, relief="sunken", anchor="w", padding=(8, 3)
        )
        status_bar.grid(row=1, column=0, sticky="ew")

    def _on_quantity_changed(self, _event: tk.Event | None = None) -> None:
        quantity = PHYSICAL_QUANTITIES[self._quantity_var.get()]
        unit_names = list(quantity.units.keys())
        self._source_combo["values"] = unit_names
        self._target_combo["values"] = unit_names
        self._source_unit_var.set(unit_names[0])
        self._target_unit_var.set(unit_names[1] if len(unit_names) > 1 else unit_names[0])
        self._perform_conversion()

    def _perform_conversion(self) -> None:
        try:
            q_name = self._quantity_var.get()
            src_name = self._source_unit_var.get()
            dst_name = self._target_unit_var.get()
            raw_val = self._input_var.get()

            converted, si_val = convert_value(q_name, src_name, dst_name, raw_val)
            quantity = PHYSICAL_QUANTITIES[q_name]
            src_symbol = quantity.units[src_name].symbol
            dst_symbol = quantity.units[dst_name].symbol

            formatted_res = f"{converted:.10g}"
            self._result_var.set(formatted_res)
            self._si_info_var.set(
                f"Эталонное значение в СИ: {si_val:.10g} {quantity.si_unit_symbol}"
            )
            self._status_var.set("Конвертация выполнена успешно")

            record = f"[{q_name}] {raw_val.strip()} {src_symbol} → {formatted_res} {dst_symbol}"
            self._history_list.insert(0, record)
        except ConversionError as err:
            self._result_var.set("Ошибка")
            self._si_info_var.set("Значение в СИ: —")
            self._status_var.set(f"Ошибка ввода: {err}")
            messagebox.showwarning("Некорректные данные", str(err), parent=self)
        except Exception as exc:
            self._status_var.set("Внутренняя ошибка приложения")
            messagebox.showerror(
                "Ошибка выполнения",
                f"Произошла непредвиденная ошибка:\n{exc}",
                parent=self,
            )

    def _swap_units(self) -> None:
        src = self._source_unit_var.get()
        dst = self._target_unit_var.get()
        self._source_unit_var.set(dst)
        self._target_unit_var.set(src)
        self._perform_conversion()

    def _copy_result(self) -> None:
        value = self._result_var.get()
        if value and value not in ("—", "Ошибка"):
            self.clipboard_clear()
            self.clipboard_append(value)
            self._status_var.set(f"Скопировано в буфер обмена: {value}")

    def _clear_all(self) -> None:
        self._input_var.set("")
        self._result_var.set("—")
        self._si_info_var.set("Значение в СИ: —")
        self._history_list.delete(0, tk.END)
        self._status_var.set("Поля и журнал очищены")

    def _apply_window_size(self, width: int, height: int) -> None:
        if width < self.MIN_WIDTH or height < self.MIN_HEIGHT:
            messagebox.showwarning(
                "Недопустимый размер",
                f"Минимальный размер окна: {self.MIN_WIDTH}×{self.MIN_HEIGHT} пикселей.",
                parent=self,
            )
            return
        self.geometry(f"{width}x{height}")
        self._status_var.set(f"Размер окна изменён на {width}×{height}")

    def _open_custom_size_dialog(self) -> None:
        width = simpledialog.askinteger(
            "Настройка ширины",
            f"Введите ширину окна (от {self.MIN_WIDTH} до 1920):",
            parent=self,
            minvalue=self.MIN_WIDTH,
            maxvalue=1920,
        )
        if width is None:
            return
        height = simpledialog.askinteger(
            "Настройка высоты",
            f"Введите высоту окна (от {self.MIN_HEIGHT} до 1080):",
            parent=self,
            minvalue=self.MIN_HEIGHT,
            maxvalue=1080,
        )
        if height is None:
            return
        self._apply_window_size(width, height)
    def _show_about_dialog(self) -> None:
        messagebox.showinfo(
            "О программе",
            "Конвертер единиц физических величин\n"
            "Архитектура: конвертация через базовые единицы системы СИ.\n"
            "Реализованы проверка физических ограничений, журнал операций и настройка окна.",
            parent=self,
        )
