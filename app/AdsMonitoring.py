from typing import Dict, Any, List
import time
import asyncio
from aiogram import Bot

from app.storage.db_service import SQLiteDBHandler
from app.utils.logger import logger
from app.parser.common_data import HEADERS
from app.parser.parser import Parse
from app.notifier.tg_sender import SendAdToTg
from config import load_config

CNF = load_config()
TG = SendAdToTg(CNF.tg_token, CNF.tg_chat_id)
bot = Bot(CNF.tg_token)

class AdsMonitoring:
    def __init__(self):
        self.config = load_config()

    def monitoring(self):
        sql = SQLiteDBHandler()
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

        good_request_count, bad_request_count = 0, 0
        for _index, url in enumerate(url_list):
            data_from_page = parser.parse(url)

            if data_from_page:
                good_request_count += 1
                logger.info(f"Сохраняю {len(data_from_page)} объявлений")
            else:
                bad_request_count += 1
                logger.info("Сохранять нечего")

            for ad_id, ad_data in data_from_page.items():
                ad_in_sql = sql.get_to_obj('ads', ad_id)


                if ad_in_sql:
                    if ad_in_sql.get('early_access') and not ad_data.get('early_access'):
                        sql.upd_obj('ads', {'early_access': None}, {'id': ad_id})
                        logger.warning(f'С объявления снят ранний доступ.\n{ad_data["link"]}')
                        TG.send_to_tg(f'С объявления снят ранний доступ.\n{ad_data["link"]}')
                    continue

                ad_data['id'] = ad_id
                sql.add_to_obj('ads', ad_data)

                if ad_data.get('early_access'):
                    logger.warning(f'Новое объявление.\n{ad_data["link"]}')
                    TG.send_to_tg(f'В {ad_data["site"]} новое объявление с ранним доступом. '
                                  f'Район:\n{ad_data["area"]}\nАдрес:{ad_data["address"]} '
                                  f'\nСтоимость аренды: {ad_data["cost"]}\n{ad_data["link"]}')

            time.sleep(self.config.pause_between_links)
            logger.info(f"Пауза {self.config.pause_between_links} сек.")

        logger.info(f"Хорошие запросы: {good_request_count}шт, плохие: {bad_request_count}шт")



if __name__ == '__main__':
    # monitoring = AdsMonitoring()
    # monitoring.monitoring()

    TG.send_to_tg('hio')
