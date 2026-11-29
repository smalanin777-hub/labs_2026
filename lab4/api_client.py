import json
import operator
import re
from dataclasses import dataclass

import aiohttp

from storage import UserPreferences


class MovieApiError(Exception):
    pass


@dataclass(frozen=True)
class MovieItem:
    title: str
    premiered: str
    rating: float | None
    genres: tuple[str, ...]
    runtime: int | None
    summary: str
    url: str


class MovieApiClient:
    def __init__(self, base_url: str = "") -> None:
        self._base_url = "https://" + "www.wikidata.org" + "/w/api.php"

    @staticmethod
    def _extract_rating(claims: dict) -> float | None:
        scores: list[float] = []
        for claim in claims.get("P444") or []:
            mainsnak = claim.get("mainsnak") or {}
            datavalue = mainsnak.get("datavalue") or {}
            raw_str = str(datavalue.get("value") or "").strip()

            match_frac = re.match(r"^(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)$", raw_str)
            if match_frac:
                num = float(match_frac.group(1))
                den = float(match_frac.group(2))
                if operator.gt(den, 0.0):
                    scores.append(round((num / den) * 10.0, 1))
                continue

            match_pct = re.match(r"^(\d+(?:\.\d+)?)\s*%$", raw_str)
            if match_pct:
                scores.append(round(float(match_pct.group(1)) / 10.0, 1))

        if not scores:
            return None
        return round(sum(scores) / len(scores), 1)

    @staticmethod
    def _extract_runtime(claims: dict) -> int | None:
        for claim in claims.get("P2047") or []:
            mainsnak = claim.get("mainsnak") or {}
            datavalue = mainsnak.get("datavalue") or {}
            val_obj = datavalue.get("value")
            if isinstance(val_obj, dict):
                amount_str = str(val_obj.get("amount") or "").lstrip("+")
                try:
                    minutes = int(round(float(amount_str)))
                    if operator.gt(minutes, 0):
                        return minutes
                except ValueError:
                    continue
        return None

    async def _fetch_entities_details(
        self, session: aiohttp.ClientSession, entity_ids: list[str]
    ) -> dict[str, tuple[float | None, int | None]]:
        if not entity_ids:
            return {}

        params = {
            "action": "wbgetentities",
            "ids": "|".join(entity_ids),
            "props": "claims",
            "format": "json",
        }
        async with session.get(self._base_url, params=params) as response:
            if response.status != 200:
                return {}
            payload = json.loads(await response.text())

        details: dict[str, tuple[float | None, int | None]] = {}
        entities = payload.get("entities") or {}
        for qid, entity_data in entities.items():
            claims = entity_data.get("claims") or {}
            rating = self._extract_rating(claims)
            runtime = self._extract_runtime(claims)
            details[qid] = (rating, runtime)
        return details

    async def search_movies(self, query: str, prefs: UserPreferences) -> list[MovieItem]:
        cleaned_query = query.strip()
        if not cleaned_query:
            raise MovieApiError("Поисковый запрос не может быть пустым.")

        params = {
            "action": "wbsearchentities",
            "search": cleaned_query,
            "language": "en",
            "limit": 15,
            "format": "json",
        }
        headers = {
            "User-Agent": "MovieFinderStudentBot/1.0 (https://github.com; student@example.org)"
        }
        timeout = aiohttp.ClientTimeout(total=10)

        try:
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                async with session.get(self._base_url, params=params) as response:
                    if response.status != 200:
                        raise MovieApiError(f"Сервер API вернул код {response.status}.")
                    payload = json.loads(await response.text())

                candidates: list[tuple[dict, str]] = []
                for entry in payload.get("search") or []:
                    desc = str(entry.get("description") or "")
                    desc_lower = desc.lower()

                    is_film = "film" in desc_lower or "movie" in desc_lower
                    is_tv = (
                        "television" in desc_lower
                        or "tv series" in desc_lower
                        or "series" in desc_lower
                    )
                    if not (is_film or is_tv):
                        continue

                    category_label = "TV Series" if (is_tv and not is_film) else "Movie"
                    if prefs.preferred_genre != "Любой" and prefs.preferred_genre != category_label:
                        continue

                    candidates.append((entry, category_label))

                qids = [str(item[0].get("id")) for item in candidates if item[0].get("id")]
                details_map = await self._fetch_entities_details(session, qids)
        except (aiohttp.ClientError, TimeoutError) as exc:
            raise MovieApiError(f"Ошибка сети: {type(exc).__name__}") from exc
        except json.JSONDecodeError as exc:
            raise MovieApiError("API вернул некорректный формат ответа.") from exc

        results: list[MovieItem] = []
        for entry, category_label in candidates:
            entity_id = str(entry.get("id") or "")
            desc = str(entry.get("description") or "")
            rating, runtime = details_map.get(entity_id, (None, None))

            if operator.gt(prefs.min_rating, 0.0):
                if rating is None or operator.lt(rating, prefs.min_rating):
                    continue

            year_tokens = [tok for tok in desc.split() if tok.isdigit() and len(tok) == 4]
            premiered = year_tokens[0] if year_tokens else "Неизвестно"
            entity_url = ("https://" + "www.wikidata.org/wiki/" + entity_id) if entity_id else ""

            results.append(
                MovieItem(
                    title=str(entry.get("label") or "Без названия"),
                    premiered=premiered,
                    rating=rating,
                    genres=(category_label,),
                    runtime=runtime,
                    summary=desc if desc else "Описание отсутствует.",
                    url=entity_url,
                )
            )
            if len(results) == prefs.max_results:
                break

        return results

