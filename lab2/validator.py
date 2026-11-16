import re
from pathlib import Path
import requests


HEX_COLOR_PATTERN = re.compile(
    r"(?<![0-9a-fA-F#])#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})(?![0-9a-fA-F])"
)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}


def is_valid_hex_color(value: str) -> bool:
    return bool(HEX_COLOR_PATTERN.fullmatch(value.strip()))


def find_hex_colors_in_text(text: str) -> list[str]:
    return HEX_COLOR_PATTERN.findall(text)


def find_in_file(file_path: str | Path, encoding: str = "utf-8") -> list[str]:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    content = path.read_text(encoding=encoding)
    return find_hex_colors_in_text(content)


def find_in_url(url: str, timeout: float = 5.0) -> list[str]:
    response = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    response.raise_for_status()
    return find_hex_colors_in_text(response.text)

