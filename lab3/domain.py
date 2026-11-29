from dataclasses import dataclass
from typing import Callable


class ConversionError(Exception):
    pass


@dataclass(frozen=True)
class UnitDefinition:
    name: str
    symbol: str
    to_si: Callable[[float], float]
    from_si: Callable[[float], float]


@dataclass(frozen=True)
class PhysicalQuantity:
    name: str
    si_unit_symbol: str
    units: dict[str, UnitDefinition]
    min_si_value: float | None = None


def _linear_unit(name: str, symbol: str, factor_to_si: float) -> UnitDefinition:
    return UnitDefinition(
        name=name,
        symbol=symbol,
        to_si=lambda val, f=factor_to_si: val * f,
        from_si=lambda si_val, f=factor_to_si: si_val / f,
    )


PHYSICAL_QUANTITIES: dict[str, PhysicalQuantity] = {
    "Длина": PhysicalQuantity(
        name="Длина",
        si_unit_symbol="м",
        min_si_value=0.0,
        units={
            "Метр (м)": _linear_unit("Метр", "м", 1.0),
            "Километр (км)": _linear_unit("Километр", "км", 1_000.0),
            "Сантиметр (см)": _linear_unit("Сантиметр", "см", 0.01),
            "Миллиметр (мм)": _linear_unit("Миллиметр", "мм", 0.001),
            "Дюйм (in)": _linear_unit("Дюйм", "in", 0.0254),
            "Фут (ft)": _linear_unit("Фут", "ft", 0.3048),
            "Морская миля (nmi)": _linear_unit("Морская миля", "nmi", 1_852.0),
        },
    ),
    "Масса": PhysicalQuantity(
        name="Масса",
        si_unit_symbol="кг",
        min_si_value=0.0,
        units={
            "Килограмм (кг)": _linear_unit("Килограмм", "кг", 1.0),
            "Грамм (г)": _linear_unit("Грамм", "г", 0.001),
            "Миллиграмм (мг)": _linear_unit("Миллиграмм", "мг", 1e-6),
            "Тонна (т)": _linear_unit("Тонна", "т", 1_000.0),
            "Фунт (lb)": _linear_unit("Фунт", "lb", 0.45359237),
            "Унция (oz)": _linear_unit("Унция", "oz", 0.028349523125),
        },
    ),
    "Температура": PhysicalQuantity(
        name="Температура",
        si_unit_symbol="K",
        min_si_value=0.0,
        units={
            "Кельвин (K)": UnitDefinition("Кельвин", "K", lambda x: x, lambda x: x),
            "Градус Цельсия (°C)": UnitDefinition(
                "Градус Цельсия", "°C", lambda c: c + 273.15, lambda k: k - 273.15
            ),
            "Градус Фаренгейта (°F)": UnitDefinition(
                "Градус Фаренгейта",
                "°F",
                lambda f: (f - 32.0) * 5.0 / 9.0 + 273.15,
                lambda k: (k - 273.15) * 9.0 / 5.0 + 32.0,
            ),
        },
    ),
    "Давление": PhysicalQuantity(
        name="Давление",
        si_unit_symbol="Па",
        min_si_value=0.0,
        units={
            "Паскаль (Па)": _linear_unit("Паскаль", "Па", 1.0),
            "Килопаскаль (кПа)": _linear_unit("Килопаскаль", "кПа", 1_000.0),
            "Мегапаскаль (МПа)": _linear_unit("Мегапаскаль", "МПа", 1_000_000.0),
            "Бар (бар)": _linear_unit("Бар", "бар", 100_000.0),
            "Атмосфера стандартная (атм)": _linear_unit("Атмосфера", "атм", 101_325.0),
            "Миллиметр рт. ст. (мм рт. ст.)": _linear_unit(
                "Миллиметр ртутного столба", "мм рт. ст.", 133.3223684
            ),
        },
    ),
    "Энергия": PhysicalQuantity(
        name="Энергия",
        si_unit_symbol="Дж",
        units={
            "Джоуль (Дж)": _linear_unit("Джоуль", "Дж", 1.0),
            "Килоджоуль (кДж)": _linear_unit("Килоджоуль", "кДж", 1_000.0),
            "Калория (кал)": _linear_unit("Калория", "кал", 4.184),
            "Килокалория (ккал)": _linear_unit("Килокалория", "ккал", 4_184.0),
            "Ватт-час (Вт·ч)": _linear_unit("Ватт-час", "Вт·ч", 3_600.0),
            "Киловатт-час (кВт·ч)": _linear_unit("Киловатт-час", "кВт·ч", 3_600_000.0),
            "Электронвольт (эВ)": _linear_unit("Электронвольт", "эВ", 1.602176634e-19),
        },
    ),
    "Скорость": PhysicalQuantity(
        name="Скорость",
        si_unit_symbol="м/с",
        min_si_value=0.0,
        units={
            "Метр в секунду (м/с)": _linear_unit("Метр в секунду", "м/с", 1.0),
            "Километр в час (км/ч)": _linear_unit("Километр в час", "км/ч", 1.0 / 3.6),
            "Миля в час (mph)": _linear_unit("Миля в час", "mph", 0.44704),
            "Узел (kn)": _linear_unit("Узел", "kn", 1_852.0 / 3_600.0),
        },
    ),
}


def convert_value(
    quantity_name: str,
    source_unit_name: str,
    target_unit_name: str,
    raw_value: str,
) -> tuple[float, float]:
    cleaned = raw_value.strip().replace(",", ".")
    if not cleaned:
        raise ConversionError("Введите числовое значение для конвертации.")

    try:
        numeric_value = float(cleaned)
    except ValueError as exc:
        raise ConversionError(f"Некорректный формат числа: '{raw_value}'.") from exc

    if numeric_value != numeric_value or abs(numeric_value) == float("inf"):
        raise ConversionError("Числовое значение должно быть конечным.")

    quantity = PHYSICAL_QUANTITIES.get(quantity_name)
    if quantity is None:
        raise ConversionError(f"Неизвестная физическая величина: '{quantity_name}'.")

    source_unit = quantity.units.get(source_unit_name)
    target_unit = quantity.units.get(target_unit_name)
    if source_unit is None or target_unit is None:
        raise ConversionError("Выбрана некорректная единица измерения.")

    si_value = source_unit.to_si(numeric_value)

    if quantity.min_si_value is not None and si_value < quantity.min_si_value - 1e-12:
        raise ConversionError(
            f"Физически недопустимое значение для величины «{quantity.name}»: "
            f"значение в СИ ({si_value:.6g} {quantity.si_unit_symbol}) "
            f"меньше минимума ({quantity.min_si_value} {quantity.si_unit_symbol})."
        )

    converted = target_unit.from_si(si_value)
    return converted, si_value

