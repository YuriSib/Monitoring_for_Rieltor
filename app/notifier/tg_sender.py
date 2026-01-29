import requests

from config import load_config


class SendAdToTg:
    def __init__(self, bot_token: str, chat_id: list, max_retries: int = 5, retry_delay: int = 5):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}/sendPhoto"
        self.max_retries = max_retries
        self.retry_delay = retry_delay


    def __send_to_tg(self, msg: str, chat_id: str | int):
        """Отправляем сообщение прямым запросом к TG API"""
        payload = {
            "chat_id": chat_id,
            "text": msg,
            "parse_mode": "MarkdownV2",
        }
        return requests.post(f"https://api.telegram.org/bot{self.bot_token}/sendMessage", json=payload)


    def send_to_tg(self, msg: str):
        for chat_id in self.chat_id:
            self.__send_to_tg(chat_id=chat_id, msg=msg)


if __name__ == "__main__":
    TG = SendAdToTg('7223100415:AAEZj3VJ9SbGU7eOeRy42AXHrv00sDixYeU', ["674796107",])
    TG.send_to_tg('hi')