"""Few-shot templates for structured extraction constraints."""

from __future__ import annotations

from typing import Any


FEW_SHOT_EXAMPLES: dict[str, list[dict[str, Any]]] = {
    "exclude_unavailable_items": [
        {
            "context": "У кав'ярні «Ранок» капучино коштує 85 грн, а чай з лимоном — 50 грн. Американо сьогодні не продають.",
            "question": "Поверни JSON-масив товарів, які зараз доступні. Для кожного вкажи name та price_uah. Не включай позиції, яких зараз немає в продажу.",
            "answer": {
                "items": [
                    {"name": "капучино", "price_uah": 85},
                    {"name": "чай з лимоном", "price_uah": 50},
                ]
            },
        },
        {
            "context": "Меню: піца маргарита — 200 грн, піца пепероні — 250 грн. Лазанья сьогодні закінчилася.",
            "question": "Поверни JSON-масив доступних страв з назвами та цінами. Виключи відсутні страви.",
            "answer": {
                "items": [
                    {"name": "піца маргарита", "price_uah": 200},
                    {"name": "піца пепероні", "price_uah": 250},
                ]
            },
        },
    ],
    "preserve_order_id": [
        {
            "context": "Замовлення №B42: 3 ручки по 15 грн і 2 олівці по 10 грн.",
            "question": "Поверни JSON з номером замовлення та товарами. Ключі: order_id, items; кожен товар має name, quantity, unit_price_uah.",
            "answer": {
                "order_id": "B42",
                "items": [
                    {"name": "ручка", "quantity": 3, "unit_price_uah": 15},
                    {"name": "олівцець", "quantity": 2, "unit_price_uah": 10},
                ],
            },
        },
    ],
    "exclude_delivery_from_items": [
        {
            "context": "Замовлення №A17: 2 блокноти по 40 грн і 1 ручка за 25 грн. Доставка коштує 60 грн.",
            "question": "Поверни JSON з номером замовлення та товарами. Не додавай вартість доставки до товарів. Ключі: order_id, items; кожен товар має name, quantity, unit_price_uah.",
            "answer": {
                "order_id": "A17",
                "items": [
                    {"name": "блокнот", "quantity": 2, "unit_price_uah": 40},
                    {"name": "ручка", "quantity": 1, "unit_price_uah": 25},
                ],
            },
        },
    ],
    "include_quantity": [
        {
            "context": "Куплено: 5 яблук по 12 грн, 3 груші по 15 грн.",
            "question": "Поверни JSON-масив товарів з name, quantity, unit_price_uah.",
            "answer": {
                "items": [
                    {"name": "яблуко", "quantity": 5, "unit_price_uah": 12},
                    {"name": "груша", "quantity": 3, "unit_price_uah": 15},
                ],
            },
        },
    ],
    "do_not_infer_missing_information": [
        {
            "context": "Зустріч команди відбудеться 14 березня о 15:30 у кабінеті 204. Організатор — Олена Коваль. Тривалість зустрічі не зазначена.",
            "question": "Поверни JSON з полями date, time, location, organizer. Не вигадуй відсутню тривалість.",
            "answer": {
                "date": "14 березня",
                "time": "15:30",
                "location": "кабінет 204",
                "organizer": "Олена Коваль",
            },
        },
        {
            "context": "Посилка відправлена зі Львова 3 червня, отримувач — Марко. Очікувана дата доставки: 7 червня. Вага посилки в повідомленні відсутня.",
            "question": "Поверни JSON з містом відправлення, датою відправлення, отримувачем і датою доставки. Не вигадуй відсутню вагу.",
            "answer": {
                "origin_city": "Львів",
                "sent_date": "3 червня",
                "recipient": "Марко",
                "delivery_date": "7 червня",
            },
        },
    ],
    "exclude_negated_action": [
        {
            "context": "У списку справ: надіслати звіт до понеділка; не публікувати фінансову таблицю; підтвердити участь до п'ятниці.",
            "question": "Поверни JSON-масив лише з діями, які потрібно виконати. Збережи строки. Виключи заборонену дію про публікацію таблиці.",
            "answer": {
                "tasks": [
                    {"action": "надіслати звіт", "deadline": "до понеділка"},
                    {"action": "підтвердити участь", "deadline": "до п'ятниці"},
                ],
            },
        },
    ],
    "preserve_dates": [
        {
            "context": "Подія: конференція 20ueva числа Kyiv, починається о 10:00, закінчується 22ueva числа.",
            "question": "Поверни JSON з датами початку та кінця, містом.",
            "answer": {
                "start_date": "20ueva числа",
                "end_date": "22ueva числа",
                "city": "Kyiv",
            },
        },
    ],
}


def get_few_shot_prompt(
    constraint: str,
    num_shots: int = 2,
    include_instruction: bool = True,
) -> str:
    """Get few-shot prompt for a specific constraint.

    Args:
        constraint: Constraint name (e.g., "exclude_unavailable_items").
        num_shots: Number of examples to include (1-2).
        include_instruction: Whether to include the instruction prefix.

    Returns:
        Formatted few-shot prompt string.
    """
    examples = FEW_SHOT_EXAMPLES.get(constraint, [])
    if not examples:
        return ""

    shots = examples[:num_shots]
    parts = []

    if include_instruction:
        parts.append("Ось приклади виконання подібних завдань:\n")

    for i, ex in enumerate(shots, 1):
        parts.append(f"Приклад {i}:")
        parts.append(f"Контекст: {ex['context']}")
        parts.append(f"Завдання: {ex['question']}")
        parts.append(f"JSON: {json.dumps(ex['answer'], ensure_ascii=False)}")
        parts.append("")

    return "\n".join(parts)


def build_few_shot_prompt(
    record: dict[str, Any],
    constraints: list[str],
    num_shots: int = 1,
) -> str:
    """Build prompt with few-shot examples for all constraints.

    Args:
        record: Dataset record with context, question.
        constraints: List of constraint strings.
        num_shots: Number of examples per constraint.

    Returns:
        Prompt with few-shot examples prepended.
    """
    few_shot_parts = []
    for constraint in constraints:
        fs = get_few_shot_prompt(constraint, num_shots=num_shots)
        if fs:
            few_shot_parts.append(fs)

    if not few_shot_parts:
        return ""

    few_shot_text = "\n---\n".join(few_shot_parts)
    return f"{few_shot_text}\n---\nТепер виконай це завдання:\n"


import json