from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


admin_menu_main = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Запустить мониторинг", callback_data="run_pars")],
    # [InlineKeyboardButton(text="Остановить мониторинг", callback_data="stop_pars")],
])
