import tomllib
from pydantic import BaseModel, Field, ValidationError, field_validator
from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path


# Жесткая привязка к корню:
# .resolve() делает путь абсолютным, .parent берет папку, где лежит этот config.py
BASE_DIR = Path(__file__).resolve().parent

# Теперь определяем все важные пути от этого корня
LOGS_DIR = BASE_DIR / "logs"
DB_PATH = BASE_DIR / "app" / "storage"

ROOT_DIR = Path(__file__).resolve().parent
config_file = f"{ROOT_DIR}/config.toml"

@dataclass
class Proxy:
    proxy_string: str
    change_ip_link: str


@dataclass
class ProxySplit:
    ip_port: str
    login: str
    password: str
    change_ip_link: str


"""Секции конфигурации"""
@dataclass
class ParsingConfig:
    # parsing
    proxy_string: str
    proxy_change_url: str
    pause_between_links: int
    avito_urls: List[str]
    cian_urls : List[str]
    pause_general: int
    max_count_of_retry: int

#     telegram
    tg_token: str
    tg_chat_id: List[int]
    admin_list: List[int]

    # params
    page_count: int
    pause_general: int
    pause_between_links: int
    use_webdriver: bool
    one_time_start: bool


"""Функция загрузки конфига"""
def load_config(path: str = config_file) -> ParsingConfig:
    with open(path, "rb") as f:
        data = tomllib.load(f)
    return ParsingConfig(**data['avito'])


if __name__ == "__main__":
    config = load_config()
    print(config.min_price)
