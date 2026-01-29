import asyncio
import os

from aiogram import Router, F, Bot, types
from aiogram.types import Message

from config import load_config
import keybords as kb
from app.utils.logger import logger
from app.AdsMonitoring import AdsMonitoring
from app.scheduler import scheduler


CONFIG = load_config()
router = Router()
bot = Bot(CONFIG.tg_token)

all_media_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'all_media')


@router.message(F.text == '/start')
async def start_fnc(message: Message):
    if str(message.from_user.id) in CONFIG.tg_chat_id:
        await bot.send_message(chat_id=message.from_user.id, text="Выбери нужный пункт",
                               reply_markup=kb.admin_menu_main)

@router.callback_query(lambda callback_query: callback_query.data.startswith('run_pars'))
async def start_handler(message: Message):
    await bot.send_message(chat_id=674796107, text="Парсинг запущен.")
    while True:
        try:
            AM = AdsMonitoring()
            AM.monitoring()
            await asyncio.sleep(30)
        except Exception as e:
            logger.error(e)
            await asyncio.sleep(30)
            continue

@router.callback_query(lambda callback_query: callback_query.data.startswith('stop_pars'))
async def stop_handler(message: Message):
    scheduler.shutdown(wait=False)
    asyncio.create_task(asyncio.to_thread(scheduler.shutdown(wait=False)))
    await message.send_message("🛑 Парсинг остановлен")