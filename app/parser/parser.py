import asyncio
import html
import json
import random
import re
import time
from urllib.parse import unquote, urlparse, parse_qs, urlencode, urlunparse
from datetime import datetime, timedelta
from typing import Dict, Any, List
from itertools import zip_longest

from bs4 import BeautifulSoup
from curl_cffi import requests
from openpyxl.styles.builtins import title
from pydantic import ValidationError
from requests.cookies import RequestsCookieJar

from common_data import HEADERS
from app.storage.db_service import SQLiteDBHandler
from app.utils.logger import logger
from app.utils.utilits import save_to_pretty_json
from config import ParsingConfig, Proxy, load_config, ROOT_DIR
from get_cookies import get_cookies
from app.notifier.tg_sender import SendAdToTg


class Parse:
    def __init__(
            self,
            config: ParsingConfig,
            headers,
            stop_event=None
    ):
        self.config = config
        self.proxy_obj = self.get_proxy_obj()
        self.db_handler = SQLiteDBHandler()
        self.tg_handler = self.get_tg_handler()
        self.stop_event = stop_event
        self.cookies = None
        self.session = requests.Session()
        self.headers = headers
        self.good_request_count = 0
        self.bad_request_count = 0

    def get_tg_handler(self) -> SendAdToTg | None:
        """Инициирует класс для работы с ТГ, если в настройках есть данные бота и чата"""
        if all([self.config.tg_token, self.config.tg_chat_id]):
            return SendAdToTg(bot_token=self.config.tg_token, chat_id=self.config.tg_chat_id)
        return None

    def _send_to_tg(self, ads: list) -> None:
        """Отправит уведомление в ТГ, если в настройках есть данные бота и чата"""
        for ad in ads:
            self.tg_handler.send_to_tg(ad=ad)

    def get_proxy_obj(self) -> Proxy | None:
        """Инициирует прокси"""
        if all([self.config.proxy_string, self.config.proxy_change_url]):
            return Proxy(
                proxy_string=self.config.proxy_string,
                change_ip_link=self.config.proxy_change_url
            )
        logger.info("Работаем без прокси")
        return None

    def get_cookies(self, max_retries: int = 1, delay: float = 2.0) -> dict | None:
        if not self.config.use_webdriver:
            return

        for attempt in range(1, max_retries + 1):
            if self.stop_event and self.stop_event.is_set():
                return None

            try:
                cookies, user_agent = asyncio.run(
                    get_cookies(proxy=self.proxy_obj, headless=True, stop_event=self.stop_event))
                if cookies:
                    logger.info(f"[get_cookies] Успешно получены cookies с попытки {attempt}")

                    self.headers["user-agent"] = user_agent
                    return cookies
                else:
                    raise ValueError("Пустой результат cookies")
            except Exception as e:
                logger.warning(f"[get_cookies] Попытка {attempt} не удалась: {e}")
                if attempt < max_retries:
                    time.sleep(delay * attempt)  # увеличиваем задержку
                else:
                    logger.error(f"[get_cookies] Все {max_retries} попытки не удались")
                    return None

    def save_cookies(self) -> None:
        """Сохраняет cookies из requests.Session в JSON-файл."""
        with open("cookies.json", "w") as f:
            json.dump(self.session.cookies.get_dict(), f)

    def load_cookies(self) -> None:
        """Загружает cookies из JSON-файла в requests.Session."""
        try:
            with open("cookies.json", "r") as f:
                cookies = json.load(f)
                jar = RequestsCookieJar()
                for k, v in cookies.items():
                    jar.set(k, v)
                self.session.cookies.update(jar)
        except FileNotFoundError:
            pass

    def fetch_data(self, url, retries=3, backoff_factor=1):
        proxy_data = None
        if self.proxy_obj:
            proxy_data = {
                          "https": f"http://{self.config.proxy_string}"
            }

        for attempt in range(1, retries + 1):
            if self.stop_event and self.stop_event.is_set():
                return

            try:
                response = self.session.get(
                    url=url,
                    headers=self.headers,
                    proxies=proxy_data,
                    cookies=self.cookies,
                    impersonate="chrome",
                    timeout=20,
                    verify=False,
                )
                logger.debug(f"Попытка {attempt}: {response.status_code}")

                if response.status_code >= 500:
                    raise requests.RequestsError(f"Ошибка сервера: {response.status_code}")
                if response.status_code in [302, 403, 429]:
                    self.bad_request_count += 1
                    self.session = requests.Session()
                    if attempt >= 3:
                        self.cookies = self.get_cookies()
                    self.change_ip()
                    raise requests.RequestsError(f"Слишком много запросов: {response.status_code}")

                self.save_cookies()
                self.good_request_count += 1
                return response.text
            except requests.RequestsError as e:
                logger.debug(f"Попытка {attempt} закончилась неуспешно: {e}")
                if attempt < retries:
                    sleep_time = backoff_factor * attempt
                    logger.debug(f"Повтор через {sleep_time} секунд...")
                    time.sleep(sleep_time)
                else:
                    logger.info("Все попытки были неуспешными")
                    return None

    @staticmethod
    def interleave_urls(avito_urls: list[str], cian_urls: list[str]) -> list[str]:
        url_list = []

        for avito, cian in zip_longest(avito_urls, cian_urls):
            if avito:
                url_list.append(avito)
            if cian:
                url_list.append(cian)

        return url_list

    def parse(self):
        avito_urls, cian_urls = [], []
        for url in self.config.avito_urls:
            avito_urls.append(url)
            avito_urls.append(self.get_next_page_url(url=url))
        for url in self.config.cian_urls:
            cian_urls.append(url)
            cian_urls.append(self.get_next_page_url(url=url))

        url_list = self.interleave_urls(avito_urls, cian_urls)
        ads_in_link = []
        for _index, url in enumerate(url_list):
            html_code = self.fetch_data(url=url, retries=self.config.max_count_of_retry)

            if not html_code:
                logger.warning(
                    f"Не удалось получить HTML для {url}, пробую заново через {self.config.pause_between_links} сек.")
                time.sleep(self.config.pause_between_links)
                continue

            if 'avito.ru' in url:
                data_from_page = self.find_json_on_avito(html_code=html_code)
                save_to_pretty_json(json_data=data_from_page, file_name="avito_clean_ru.json", path=ROOT_DIR)
            elif 'cian.ru' in url:
                data_from_page = self.find_json_on_cian(html_code=html_code)
            else:
                raise ValueError('Некорректный URL')



            logger.info(f"Пауза {self.config.pause_between_links} сек.")
            time.sleep(self.config.pause_between_links)

        if ads_in_link:
            logger.info(f"Сохраняю {len(ads_in_link)} объявлений")
            logger.warning('Объявления пока не сохраняются!')
        else:
            logger.info("Сохранять нечего")

        logger.info(f"Хорошие запросы: {self.good_request_count}шт, плохие: {self.bad_request_count}шт")

        if self.config.one_time_start and self.tg_handler:
            self.tg_handler.send_to_tg(msg="Парсинг и Циан завершён. Все ссылки обработаны")
            self.stop_event = True

    @staticmethod
    def find_json_on_avito(html_code, data_type: str = "mime") -> dict:
        """Распаршиваем полученный html. """
        soup = BeautifulSoup(html_code, "html.parser")
        try:
            ads_dirty_data = {}
            for _script in soup.select('script'):
                script_type = _script.get('type')

                if data_type == 'mime' and script_type == 'mime/invalid':
                    script_content = html.unescape(_script.text)
                    parsed_data = json.loads(script_content)

                    if 'state' in parsed_data:
                        ads_dirty_data = parsed_data['state']
                    elif 'data' in parsed_data:
                        logger.info("data")
                        ads_dirty_data = parsed_data['data']
                    else:
                        ads_dirty_data = parsed_data
                    break

            ads_dirty_data = ads_dirty_data.get("data", {}).get("catalog") or {}
            ad_data = {}
            ads_key = ''
            for key in ['items', 'extraBlockItems']:
                if ads_dirty_data.get(key):
                    ads_key = key

            for ad in ads_dirty_data[ads_key]:
                ad_id = ad.get('id')
                if not ad_id:
                    continue

                early_access = False
                badges = ad['iva']['BadgeBarStep'][0].get('payload').get('badges')
                if any(b.get("title") == "Может быстро уйти" for b in badges):
                    early_access = True

                area_data = ad.get('title').split(',')
                geo = ad.get('geo')

                ad_data[ad_id] = {
                    'early_access': early_access,
                    'area': area_data[1].strip('м²').strip(' ') if area_data else None,
                    'address': f"{geo.get('geoReferences')[0].get('content')} {geo['formattedAddress']}",
                    'subway': None,
                    'cost': ad['priceDetailed']['value'],
                    'link': f"https://www.avito.ru{ad['urlPath']}",
                    'publication_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                }
            return ad_data
        except Exception as err:
            logger.error(f"Ошибка при поиске информации на странице: {err}")
        return {}

    @staticmethod
    def find_json_on_cian(html_code, data_type: str = "mime") -> dict:
        """Распаршиваем полученный html. """
        soup = BeautifulSoup(html_code, "html.parser")
        all_ads = soup.select('div article')
        ads_data = {}
        for ad in all_ads:
            try:
                general_section = ad.find_all('div', {'data-name': 'GeneralInfoSectionRowComponent'})
                if not general_section:
                    raise ValueError("Нужный селектор найден, но не совпал с ожидаемым количеством вложений!")

                early_access = False
                if len(general_section) == 6:
                    cian_data = general_section[1].get_text() if len(general_section) == 6 else None
                    early_access = True if "Ранний доступ" in cian_data else False

                if general_section[0].select('div'):
                    area_data = general_section[0].select_one('div').get_text(strip=True).split(',')
                else:
                    area_data = general_section[0].select_one('span').get_text(strip=True).split(',')
                area = int(area_data[1].strip('м²'))

                geo_data = general_section[1] if len(general_section) == 5 else general_section[2]
                subway = geo_data.select_one('div[data-name="SpecialGeo"] a').get_text(strip=True)
                address = ' '.join([i.get_text() for i in geo_data.select('div a[data-name]')])

                cost_data = (general_section[2] if len(general_section) == 5 else general_section[3]).get_text()
                cost = int(''.join(cost_data.split(' ₽')[0].split(' ')))

                link = general_section[0].select_one('a').get('href')
                ads_id = [int(i) for i in link.split('/') if i.isdigit()][0]

                date_data = ad.select_one('div.x31de4314--cb3605--absolute').get_text()
                if "вчера" in date_data:
                    publication_time = f"{(datetime.now() - timedelta(days=1)).strftime('%d.%m.%y')} {date_data.split(' ')[1]}"
                else:
                    publication_time = f"{datetime.now().strftime('%d.%m.%y')} {date_data.split(' ')[1]}"

                ads_data[ads_id] = {
                    'early_access': early_access,
                    'area': area,
                    'address': address,
                    'subway': subway,
                    'cost': cost,
                    'link': link,
                    'publication_time': publication_time,
                }
            except Exception as err:
                logger.error("Ошибка при попытке получить данные с блока объявления", err)
                continue
        return ads_data

    @staticmethod
    def _add_promotion_to_ads(ads: list) -> list:
        for ad in ads:
            ad.isPromotion = any(
                v.get("title") == "Продвинуто"
                for step in (ad.iva or {}).get("DateInfoStep", [])
                for v in step.payload.get("vas", [])
            )
        return ads

    def _filter_by_recent_time(self, ads: list) -> list:
        if not self.config.max_age:
            return ads
        try:
            return [ad for ad in ads if
                    self._is_recent(timestamp_ms=ad.sortTimeStamp, max_age_seconds=self.config.max_age)]
        except Exception as err:
            logger.debug(f"Ошибка при отсеивании слишком старых объявлений: {err}")
            return ads

    def _filter_by_reserve(self, ads: list) -> list:
        if not self.config.ignore_reserv:
            return ads
        try:
            return [ad for ad in ads if not ad.isReserved]
        except Exception as err:
            logger.debug(f"Ошибка при отсеивании объявлений в резерве: {err}")
            return ads

    def _filter_by_promotion(self, ads: list) -> list:
        ads = self._add_promotion_to_ads(ads=ads)
        if not self.config.ignore_promotion:
            return ads
        try:
            return [ad for ad in ads if not ad.isPromotion]
        except Exception as err:
            logger.debug(f"Ошибка при отсеивании продвинутых объявлений: {err}")
            return ads

    def change_ip(self) -> bool:
        if not self.config.proxy_change_url:
            logger.info("Сейчас бы была смена ip, но мы без прокси")
            return False
        logger.info("Меняю IP")
        try:
            res = requests.get(url=self.config.proxy_change_url, verify=False)
            if res.status_code == 200:
                logger.info("IP изменен")
                return True
        except Exception as err:
            logger.info(f"При смене ip возникла ошибка: {err}")
        logger.info("Не удалось изменить IP, пробую еще раз")
        time.sleep(random.randint(3, 10))
        return self.change_ip()

    @staticmethod
    def _extract_seller_slug(data):
        match = re.search(r"/brands/([^/?#]+)", str(data))
        if match:
            return match.group(1)
        return None

    @staticmethod
    def _is_phrase_in_ads(ad, phrases: list) -> bool:
        full_text_from_ad = (ad.title + ad.description).lower()
        return any(phrase.lower() in full_text_from_ad for phrase in phrases)

    def is_viewed(self, ad) -> bool:
        """Проверяет, есть ли объявление в БД, либо не обновлялось ли оно."""
        return self.db_handler.record_exists(record_id=ad.id, price=ad.priceDetailed.value)

    @staticmethod
    def _is_recent(timestamp_ms: int, max_age_seconds: int) -> bool:
        now = datetime.utcnow()
        published_time = datetime.utcfromtimestamp(timestamp_ms / 1000)
        return (now - published_time) <= timedelta(seconds=max_age_seconds)

    def __save_data(self, ads: list) -> None:
        """Сохраняет результат в файл keyword*.xlsx и в БД"""
        try:
            self.xlsx_handler.append_data_from_page(ads=ads)
        except Exception as err:
            logger.info(f"При сохранении в Excel ошибка {err}")

    def __save_viewed(self, ads: list) -> None:
        """Сохраняет просмотренные объявления"""
        try:
            self.db_handler.add_record_from_page(ads=ads)
        except Exception as err:
            logger.info(f"При сохранении в БД ошибка {err}")

    def get_next_page_url(self, url: str):
        """Получает следующую страницу"""
        try:
            url_parts = urlparse(url)
            query_params = parse_qs(url_parts.query)
            current_page = int(query_params.get('p', [1])[0])
            query_params['p'] = current_page + 1
            if self.config.one_time_start:
                logger.debug(f"Страница {current_page}")

            new_query = urlencode(query_params, doseq=True)
            next_url = urlunparse((url_parts.scheme, url_parts.netloc, url_parts.path, url_parts.params, new_query,
                                   url_parts.fragment))
            return next_url
        except Exception as err:
            logger.error(f"Не смог сформировать ссылку на следующую страницу для {url}. Ошибка: {err}")



if __name__ == "__main__":
    try:
        config = load_config()
    except Exception as err:
        logger.error(f"Ошибка загрузки конфига: {err}")
        exit(1)

    while True:
        try:
            parser = Parse(config, HEADERS)
            parser.parse()

            if config.one_time_start:
                logger.info("Парсинг завершен т.к. включён one_time_start в настройках")
                break
            logger.info(f"Парсинг завершен. Пауза {config.pause_general} сек")
            time.sleep(config.pause_general)
        except Exception as err:
            logger.error(f"Произошла ошибка {err}. Будет повторный запуск через 30 сек.")
            time.sleep(30)
