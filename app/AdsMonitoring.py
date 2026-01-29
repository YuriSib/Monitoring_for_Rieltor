from typing import Dict, Any, List
import time
import asyncio
from aiogram import Bot
import threading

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
    stop_event = threading.Event()

    def __init__(self):
        self.config = load_config()

    def monitoring(self):
        if self.stop_event.is_set():
            return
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
        add_cnt = 0
        upd_cnt = 0
        for _index, url in enumerate(url_list):
            if self.stop_event.is_set():
                logger.info("Мониторинг остановлен")
                return
            data_from_page = parser.parse(url)

            if data_from_page:
                good_request_count += 1
                logger.info(f"Сохраняю {len(data_from_page)} объявлений")
            else:
                bad_request_count += 1
                logger.info("Сохранять нечего")
                continue

            for ad_id, ad_data in data_from_page.items():
                ad_in_sql = sql.get_to_obj('ads', ad_id)
                msg_params = (f'|Адрес:{ad_data["address"]}| Метро: {ad_data["subway"]} | '
                              f'Площадь: {ad_data["area"]} м² | '
                              f'|Стоимость аренды: {ad_data["cost"]}|{ad_data["link"]}')

                if ad_in_sql:
                    if ad_in_sql.get('early_access') and not ad_data.get('early_access'):
                        sql.upd_obj('ads', {'early_access': False}, {'id': ad_id})
                        logger.warning(f'С объявления снят ранний доступ.\n{ad_data["link"]}')
                        TG.send_to_tg(f'С объявления снят ранний доступ.\n{ad_data["link"]}')
                        upd_cnt += 1
                        time.sleep(0.5)
                    continue

                ad_data['id'] = ad_id
                sql.add_to_obj('ads', ad_data)

                if ad_data.get('early_access'):
                    logger.warning(f'Новое объявление.\n{ad_data["link"]}')
                    TG.send_to_tg(f'В {ad_data["site"]} новое объявление с ранним доступом.\n{msg_params}')
                    add_cnt += 1
                    time.sleep(0.5)
            # Позволит остановить парсинг при поступлении команды их хендлера
            logger.info(f"Пауза {self.config.pause_between_links} сек.")
            for _ in range(self.config.pause_between_links):
                if self.stop_event.is_set():
                    return
                time.sleep(1)
        logger.info(f"Хорошие запросы: {good_request_count}шт, плохие: {bad_request_count}шт")
        logger.info(f"Добавлено объектов: {add_cnt}. Обновлено: {upd_cnt}шт")


if __name__ == '__main__':
    logger.info('Начинаю цикл мониторинга')
    while True:
        monitoring = AdsMonitoring()
        monitoring.monitoring()
        time.sleep(30)
