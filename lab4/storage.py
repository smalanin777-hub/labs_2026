import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class UserPreferences:
    min_rating: float = 0.0
    preferred_genre: str = "Любой"
    max_results: int = 5


class SettingsStorage:
    def __init__(self, file_path: str) -> None:
        self._path = Path(file_path)
        self._data: dict[str, dict] = self._load()

    def _load(self) -> dict[str, dict]:
        if not self._path.exists():
            return {}
        try:
            content = self._path.read_text(encoding="utf-8")
            parsed = json.loads(content)
            return parsed if isinstance(parsed, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _save(self) -> None:
        self._path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get_preferences(self, user_id: int) -> UserPreferences:
        raw = self._data.get(str(user_id))
        if not raw:
            return UserPreferences()
        return UserPreferences(
            min_rating=float(raw.get("min_rating", 0.0)),
            preferred_genre=str(raw.get("preferred_genre", "Любой")),
            max_results=int(raw.get("max_results", 5)),
        )

    def update_preferences(self, user_id: int, prefs: UserPreferences) -> None:
        self._data[str(user_id)] = asdict(prefs)
        self._save()

