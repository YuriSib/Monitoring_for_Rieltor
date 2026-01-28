import json
from pathlib import Path
import os
from datetime import datetime, timezone, timedelta


root_dir = Path(__file__).resolve().parent.parent.parent

def save_to_pretty_json(json_data, file_name, path):
    file_path = path / file_name
    if file_path.exists():
        file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=4)


def n_day_back(quantity_days) -> int:
    """Минус N дней"""
    now_utc = datetime.now(timezone.utc)
    days_ago = now_utc - timedelta(days=quantity_days)
    return int(days_ago.timestamp() * 1000)


def ms_to_datetime(ms: int, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Превращает миллисекунды в читаемую строку.
    :param ms: Время в миллисекундах (int).
    :param fmt: Формат вывода (по умолчанию ГГГГ-ММ-ДД ЧЧ:ММ:СС).
    :return: Отформатированная строка с датой.
    """
    # Переводим в секунды (ms / 1000)
    seconds = ms / 1000.0

    # Создаем объект datetime (из UTC или локального времени)
    dt = datetime.fromtimestamp(seconds)

    return dt.strftime(fmt)


if __name__ == "__main__":
    ago = n_day_back(21)
    print(ms_to_datetime(ago))