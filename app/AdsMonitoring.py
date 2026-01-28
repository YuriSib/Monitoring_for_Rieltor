from typing import Dict, Any, List

from app.storage.db_service import SQLiteDBHandler
from app.utils.logger import logger
from app.parser.common_data import HEADERS
from app.parser.parser import Parse
from config import load_config


class AdsMonitoring:
    def __init__(self):
        self.config = load_config()

    def monitoring(self):
        avito = AvitoParse(self.config, HEADERS)
        cian = CianParse(self.config, HEADERS)

