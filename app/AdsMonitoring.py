from typing import Dict, Any, List
import time

from app.storage.db_service import SQLiteDBHandler
from app.utils.logger import logger
from app.parser.common_data import HEADERS
from app.parser.parser import Parse
from config import load_config


class AdsMonitoring:
    def __init__(self):
        self.config = load_config()

    def monitoring(self):
        config = load_config()
        parser = Parse(config=config, headers=HEADERS)

        avito_urls, cian_urls = [], []
        for url in self.config.avito_urls:
            avito_urls.append(url)
            avito_urls.append(parser.get_next_page_url(url=url))
        for url in self.config.cian_urls:
            cian_urls.append(url)
            cian_urls.append(parser.get_next_page_url(url=url))

        url_list = parser.interleave_urls(avito_urls, cian_urls)
        ads_in_link = []
        for _index, url in enumerate(url_list):
            data_from_page = parser.parse(url)

            logger.info(f"Пауза {self.config.pause_between_links} сек.")
            time.sleep(self.config.pause_between_links)

            if data_from_page:
                ads_in_link.extend(data_from_page)
                logger.info(f"Сохраняю {len(data_from_page)} объявлений")
            else:
                logger.info("Сохранять нечего")
        logger.info(f"Было найдено {len(ads_in_link)} объявлений")
        logger.info(f"Хорошие запросы: {self.good_request_count}шт, плохие: {self.bad_request_count}шт")

        for ad in ads_in_link:
            sql = SQLiteDBHandler()
            ad_in_sql = sql.get_to_obj('ads', ad['id'])

if __name__ == '__main__':
    monitoring = AdsMonitoring()
    monitoring.monitoring()


