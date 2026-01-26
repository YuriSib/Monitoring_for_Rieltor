import asyncio
import os

from aiogram import Router, F, Bot, types
from aiogram.types import Message, FSInputFile, InputMediaPhoto
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.enums import ParseMode

from config import ParsingConfig, load_config
from app.parser.wildberries import WildberriesParse
import keybords as kb
from logger import logger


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
async def run_pars(message: Message):
    while True:
        try:
            WP = WildberriesParse(config=CONFIG)
            while True:
                WP.parse()
                await asyncio.sleep(CONFIG.pause_between_links)

        except Exception as e:
            logger.critical(f"В pars() Произошла ошибка! Бот будет перезапущен автоматически\n{e}")