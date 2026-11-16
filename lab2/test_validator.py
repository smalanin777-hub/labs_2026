import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import requests
from validator import (
    DEFAULT_HEADERS,
    find_hex_colors_in_text,
    find_in_file,
    find_in_url,
    is_valid_hex_color,
)


class TestHexColorValidator(unittest.TestCase):

    def test_valid_hex_colors(self) -> None:
        valid_colors = [
            "#000",
            "#FFF",
            "#abc",
            "#1234",
            "#ABCD",
            "#000000",
            "#FFFFFF",
            "#ff5733",
            "#1A2B3C",
            "#12345678",
            "#AABBCCDD",
            "  #0f8  ",
        ]
        for color in valid_colors:
            with self.subTest(color=color):
                self.assertTrue(is_valid_hex_color(color))

    def test_invalid_hex_colors(self) -> None:
        invalid_colors = [
            "",
            "   ",
            "#",
            "#1",
            "#12",
            "#12345",
            "#1234567",
            "#123456789",
            "FFF",
            "123456",
            "##FFFFFF",
            "#GGG",
            "#12345G",
            "#12 345",
            "#-12345",
            "rgb(255, 0, 0)",
        ]
        for color in invalid_colors:
            with self.subTest(color=color):
                self.assertFalse(is_valid_hex_color(color))

    def test_find_in_text(self) -> None:
        text = (
            "Colors: #fff, #123456, #AABBCCDD, invalid #12, #12345, "
            "#1234567, ##000, #GGGGGG, css { color: #09f; border: #1a2b3c4d; }"
        )
        expected = ["#fff", "#123456", "#AABBCCDD", "#09f", "#1a2b3c4d"]
        self.assertEqual(find_hex_colors_in_text(text), expected)

    def test_find_in_file_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = Path(tmp_dir) / "styles.css"
            file_path.write_text(
                "body { background-color: #1e1e1e; color: #D4D4D4; }\n"
                ".error { border-color: #ff000080; invalid: #12345; }",
                encoding="utf-8",
            )
            result = find_in_file(file_path)
            self.assertEqual(result, ["#1e1e1e", "#D4D4D4", "#ff000080"])

    def test_find_in_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            find_in_file("missing_styles_999.css")

    @patch("validator.requests.get")
    def test_find_in_url_success(self, mock_get: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.text = (
            "<style>.btn { background: #28a745; box-shadow: 0 0 5px #0003; }</style>"
            "<span>Bad: #1234567</span>"
        )
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        result = find_in_url("https://example.com")
        self.assertEqual(result, ["#28a745", "#0003"])
        mock_get.assert_called_once_with(
            "https://example.com",
            headers=DEFAULT_HEADERS,
            timeout=5.0,
        )

    @patch("validator.requests.get")
    def test_find_in_url_http_error(self, mock_get: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = requests.HTTPError("404 Not Found")
        mock_get.return_value = mock_response

        with self.assertRaises(requests.HTTPError):
            find_in_url("https://example.com")


if __name__ == "__main__":
    unittest.main()

