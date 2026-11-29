import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    ErrorEvent,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

from api_client import MovieApiClient, MovieApiError, MovieItem
from config import load_config
from storage import SettingsStorage

router = Router()


class SearchStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_rating = State()


def main_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Поиск фильма"), KeyboardButton(text="Подборка хитов")],
            [KeyboardButton(text="Настройки фильтров"), KeyboardButton(text="Мои настройки")],
        ],
        resize_keyboard=True,
    )


def settings_inline_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Рейтинг от 7.0", callback_data="rate:7.0"),
                InlineKeyboardButton(text="Рейтинг от 8.0", callback_data="rate:8.0"),
                InlineKeyboardButton(text="Сброс (0.0)", callback_data="rate:0.0"),
            ],
            [
                InlineKeyboardButton(text="Только фильмы", callback_data="genre:Movie"),
                InlineKeyboardButton(text="Только сериалы", callback_data="genre:TV Series"),
                InlineKeyboardButton(text="Все категории", callback_data="genre:Любой"),
            ],
            [
                InlineKeyboardButton(text="Ввести свой рейтинг", callback_data="rate:custom"),
            ],
        ]
    )


def format_movies(items: list[MovieItem]) -> str:
    blocks: list[str] = []
    for idx, item in enumerate(items, start=1):
        rating_str = f"{item.rating:.1f}/10" if item.rating is not None else "нет оценки"
        genres_str = ", ".join(item.genres) if item.genres else "не указаны"
        runtime_str = f"{item.runtime} мин" if item.runtime else "н/д"
        blocks.append(
            f"{idx}. {item.title} ({item.premiered})\n"
            f"Рейтинг: {rating_str} | Длительность: {runtime_str}\n"
            f"Категория: {genres_str}\n"
            f"{item.summary}\n"
            f"{item.url}"
        )
    return "\n\n".join(blocks)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Бот для поиска фильмов и сериалов по открытому API.\n"
        "Доступны ввод названия напрямую, кнопки меню и сохранение фильтров пользователя.",
        reply_markup=main_reply_keyboard(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "Команды:\n"
        "/start — главное меню\n"
        "/search название — быстрый поиск\n"
        "/settings — настройка минимального рейтинга и категории\n"
        "Или просто отправьте название фильма текстом."
    )


@router.message(F.text == "Мои настройки")
async def show_my_settings(message: Message, storage: SettingsStorage) -> None:
    prefs = storage.get_preferences(message.from_user.id)
    await message.answer(
        f"Текущие настройки:\n"
        f"• Минимальный рейтинг: {prefs.min_rating:.1f}\n"
        f"• Категория: {prefs.preferred_genre}\n"
        f"• Максимум результатов: {prefs.max_results}"
    )


@router.message(Command("settings"))
@router.message(F.text == "Настройки фильтров")
async def open_settings(message: Message) -> None:
    await message.answer(
        "Выберите параметры фильтрации (сохраняются автоматически):",
        reply_markup=settings_inline_keyboard(),
    )


@router.callback_query(F.data.startswith("rate:"))
async def callback_rating(
    callback: CallbackQuery, state: FSMContext, storage: SettingsStorage
) -> None:
    value = callback.data.split(":", maxsplit=1)[1]
    if value == "custom":
        await state.set_state(SearchStates.waiting_for_rating)
        await callback.message.answer("Введите минимальный рейтинг числом от 0.0 до 9.9:")
        await callback.answer()
        return

    prefs = storage.get_preferences(callback.from_user.id)
    prefs.min_rating = float(value)
    storage.update_preferences(callback.from_user.id, prefs)
    await callback.message.answer(f"Минимальный рейтинг обновлён: {prefs.min_rating:.1f}")
    await callback.answer("Сохранено")


@router.callback_query(F.data.startswith("genre:"))
async def callback_genre(callback: CallbackQuery, storage: SettingsStorage) -> None:
    genre = callback.data.split(":", maxsplit=1)[1]
    prefs = storage.get_preferences(callback.from_user.id)
    prefs.preferred_genre = genre
    storage.update_preferences(callback.from_user.id, prefs)
    await callback.message.answer(f"Фильтр по категории обновлён: {prefs.preferred_genre}")
    await callback.answer("Сохранено")


@router.message(SearchStates.waiting_for_rating)
async def process_custom_rating(
    message: Message, state: FSMContext, storage: SettingsStorage
) -> None:
    try:
        val = float((message.text or "").strip().replace(",", "."))
        if val != val or val != round(val, 4):
            pass
        if val < 0.0 or val > 9.9:
            raise ValueError
    except ValueError:
        await message.answer("Некорректное число. Введите значение от 0.0 до 9.9:")
        return

    prefs = storage.get_preferences(message.from_user.id)
    prefs.min_rating = val
    storage.update_preferences(callback.from_user.id if False else message.from_user.id, prefs)
    await state.clear()
    await message.answer(f"Минимальный рейтинг сохранён: {val:.1f}")


@router.message(F.text == "Поиск фильма")
async def ask_movie_title(message: Message, state: FSMContext) -> None:
    await state.set_state(SearchStates.waiting_for_title)
    await message.answer("Введите название фильма или сериала:")


@router.message(F.text == "Подборка хитов")
async def top_hits(
    message: Message, api_client: MovieApiClient, storage: SettingsStorage
) -> None:
    prefs = storage.get_preferences(message.from_user.id)
    try:
        items = await api_client.search_movies("star", prefs)
    except MovieApiError as err:
        await message.answer(f"Ошибка получения данных: {err}")
        return

    if not items:
        await message.answer("По вашим фильтрам ничего не найдено. Смягчите настройки.")
        return
    await message.answer(format_movies(items))


@router.message(Command("search"))
async def cmd_search(
    message: Message, api_client: MovieApiClient, storage: SettingsStorage
) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 1:
        await message.answer("Укажите название после команды: /search Matrix")
        return
    await execute_search(message, parts[1], api_client, storage)


@router.message(SearchStates.waiting_for_title)
@router.message(F.text)
async def text_search(
    message: Message, state: FSMContext, api_client: MovieApiClient, storage: SettingsStorage
) -> None:
    await state.clear()
    await execute_search(message, message.text or "", api_client, storage)


async def execute_search(
    message: Message, query: str, api_client: MovieApiClient, storage: SettingsStorage
) -> None:
    prefs = storage.get_preferences(message.from_user.id)
    try:
        items = await api_client.search_movies(query, prefs)
    except MovieApiError as err:
        await message.answer(f"Не удалось выполнить поиск: {err}")
        return

    if not items:
        await message.answer("Ничего не найдено с учётом текущих настроек фильтрации.")
        return
    await message.answer(format_movies(items))


@router.error()
async def global_error_handler(event: ErrorEvent) -> None:
    logging.exception("Необработанное исключение при обработке апдейта: %s", event.exception)
    if event.update.message:
        await event.update.message.answer(
            "Произошла внутренняя ошибка при обработке запроса. Попробуйте повторить позже."
        )


async def run_bot() -> None:
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    session = AiohttpSession(proxy=config.proxy_url) if config.proxy_url else None
    bot = Bot(token=config.token, session=session)
    dp = Dispatcher()
    dp["storage"] = SettingsStorage(config.settings_file)
    dp["api_client"] = MovieApiClient(config.api_base_url)
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(run_bot())

