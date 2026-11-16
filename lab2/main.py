import os
import signal
import sys
import requests
from validator import (
    find_hex_colors_in_text,
    find_in_file,
    find_in_url,
    is_valid_hex_color,
)


class ExitRequested(Exception):
    pass


class HomeRequested(Exception):
    pass


def handle_sigquit(signum: int, frame: object) -> None:
    sys.stdout.write("\nQuit (core dumped)\n")
    sys.stdout.flush()
    os._exit(128 + signum)


def read_input(prompt: str, allow_home: bool = True) -> str:
    while True:
        try:
            value = input(prompt)
        except KeyboardInterrupt:
            sys.stdout.write("\n")
            sys.stdout.flush()
            continue
        except EOFError:
            sys.stdout.write("^D\n")
            sys.stdout.flush()
            continue

        normalized = value.strip().lower()
        if normalized in {"q", "quit"}:
            raise ExitRequested()
        if allow_home and normalized in {"h", "home"}:
            raise HomeRequested()
        return value


def run_cli() -> None:
    signal.signal(signal.SIGQUIT, handle_sigquit)

    menu = (
        "\nВыберите режим работы (h/home — в меню, q/quit — выход):\n"
        "1. Проверить один HEX-цвет\n"
        "2. Найти все HEX-цвета в тексте (ручной ввод)\n"
        "3. Найти все HEX-цвета в файле\n"
        "4. Найти все HEX-цвета на веб-странице по URL\n"
        "Ваш выбор: "
    )

    while True:
        try:
            choice = read_input(menu, allow_home=False).strip()

            if choice == "1":
                user_input = read_input("Введите HEX-цвет (например, #FF5733): ")
                result = is_valid_hex_color(user_input)
                print("Результат: корректный HEX-цвет" if result else "Результат: некорректный HEX-цвет")
            elif choice == "2":
                user_text = read_input("Введите текст: ")
                matches = find_hex_colors_in_text(user_text)
                print(f"Найдено ({len(matches)}): {matches}")
            elif choice == "3":
                path = read_input("Введите путь к файлу: ").strip()
                try:
                    matches = find_in_file(path)
                    print(f"Найдено ({len(matches)}): {matches}")
                except (OSError, UnicodeDecodeError) as exc:
                    print(f"Ошибка чтения файла: {exc}", file=sys.stderr)
            elif choice == "4":
                url = read_input("Введите URL: ").strip()
                print("Загрузка страницы...")
                try:
                    matches = find_in_url(url)
                    print(f"Найдено ({len(matches)}): {matches}")
                except requests.RequestException as exc:
                    print(f"Ошибка HTTP-запроса: {exc}", file=sys.stderr)
            else:
                print("Неизвестная команда.")
        except KeyboardInterrupt:
            sys.stdout.write("\nОперация прервана.\n")
            sys.stdout.flush()
            continue
        except HomeRequested:
            continue
        except ExitRequested:
            break


if __name__ == "__main__":
    run_cli()

