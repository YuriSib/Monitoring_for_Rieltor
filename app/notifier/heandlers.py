import asyncio
import os

from aiogram import Router, F, Bot, types
from aiogram.types import Message

from config import load_config
import keybords as kb
from app.utils.logger import logger
from app.AdsMonitoring import AdsMonitoring
from app.scheduler import scheduler
from app.utils.start_stop import start_monitoring, stop_monitoring


CONFIG = load_config()
router = Router()
bot = Bot(CONFIG.tg_token)

all_media_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'all_media')


@router.message(F.text == '/start')
async def start_fnc(message: Message):
    if message.from_user.id in CONFIG.admin_list:
        await bot.send_message(chat_id=message.from_user.id, text="Выбери нужный пункт",
                               reply_markup=kb.admin_menu_main)

@router.callback_query(lambda callback_query: callback_query.data.startswith('run_pars'))
async def start_handler(message: Message):
    if start_monitoring():
        await bot.send_message(chat_id=message.from_user.id, text="✅ Парсинг запущен")
    else:
        await bot.send_message(chat_id=message.from_user.id, text="⚠️ Парсинг уже работает")

@router.callback_query(lambda c: c.data == "stop_pars")
async def stop_handler(callback: types.CallbackQuery):
    stop_monitoring()
    await callback.message.answer("⛔ Парсинг остановлен")