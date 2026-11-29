import traceback
from tkinter import messagebox

from ui import UnitConverterApp


def main() -> None:
    app = UnitConverterApp()

    def handle_tk_exception(exc_type: type[BaseException], exc_value: BaseException, exc_tb) -> None:
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        messagebox.showerror(
            "Перехваченное исключение",
            f"Возникла ошибка при обработке события:\n{exc_value}\n\nПодробности:\n{details[:400]}",
            parent=app,
        )

    app.report_callback_exception = handle_tk_exception
    app.mainloop()


if __name__ == "__main__":
    main()
