from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


admin_menu_main = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Запустить мониторинг", callback_data="run_pars")],
    [InlineKeyboardButton(text="Добавить значение ключа", callback_data="add_key_words")],
    [InlineKeyboardButton(text="Все ключи", callback_data="report_users")],
])
