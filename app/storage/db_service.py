import sqlite3
from pathlib import Path

from app.storage import sql_query
from app.utils.logger import logger
from typing import Dict, Any, List
from config import DB_PATH


class SQLiteDBHandler:
    """Работа с БД sqlite"""
    def __init__(self, db_path: str = DB_PATH / "beer.db"):
        self.db_path = Path(db_path)
        self.conn: sqlite3.Connection | None = None
        self._connect()

    def _connect(self):
        is_memory = str(self.db_path) == ":memory:"
        db_exists = False if is_memory else self.db_path.exists()

        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")

        if not db_exists:
            self.__initialize()

    def __initialize(self):
        with self.conn:
            try:
                self.conn.execute(sql_query.CREATE_ADS_TABLE)
            except sqlite3.Error as e:
                print("Ошибка при создании таблиц:", e)

    def add_to_obj(self, table_name: str, object_data: dict):
        """
            Универсальная функция добавления объекта в таблицу.
            table_name: имя таблицы
            object_data: словарь {поле: значение}
        """
        if not object_data:
            raise ValueError("Нет данных для вставки")

        columns = ", ".join(object_data.keys())
        placeholders = ", ".join(["?"] * len(object_data))
        values = tuple(object_data.values())

        query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"

        with self.conn:
            self.conn.execute("PRAGMA foreign_keys = ON;")
            cursor = self.conn.cursor()
            cursor.execute(query, values)
            self.conn.commit()
            logger.info(f'В модель {table_name} добавлен объект {object_data}')
            return cursor.lastrowid

    def upd_obj(self, table_name: str, values: Dict[str, Any], pk: Dict[str, Any]) -> int:
        """
        Универсальный UPDATE для SQLite

        :param table_name: имя таблицы
        :param values: {поле: новое_значение}
        :param pk: {primary_key_field: value} (может быть составным)
        :return: количество обновлённых строк
        """

        set_clause = ", ".join(f"{field} = ?" for field in values.keys())
        where_clause = " AND ".join(f"{field} = ?" for field in pk.keys())

        sql = sql_query.UPDATE(table_name=table_name, set_clause=set_clause, where_clause=where_clause)

        params = list(values.values()) + list(pk.values())

        cursor = self.conn.cursor()
        cursor.execute(sql, params)
        self.conn.commit()
        logger.info(f'В модели {table_name} был обновлен объект {pk} {values}')
        return cursor.rowcount

    def get_to_obj(self, table_name: str, value, field: str = 'id'):
        """
            Универсальная функция получит объект из таблицы, по значению его поля.
            table_name: имя таблицы
            kwargs: словарь {поле: значение}
        """
        with self.conn:
            self.conn.execute("PRAGMA foreign_keys = ON;")
            cursor = self.conn.cursor()
            cursor.execute(f"SELECT * FROM {table_name} WHERE {field} = ?", (value,))
            self.conn.commit()
            result = cursor.fetchone()
            if result:
                return dict(result)
            return None

    def get_all_obj(self, table_name: str, fields: tuple[str, ...]) -> List[Dict[str, Any]] | None:
        """
         Возвращает все записи из таблицы с указанными полями.

         table_name: имя таблицы
         fields: кортеж полей ('id', 'name', 'price')
         """
        columns = ", ".join(fields)
        query = f"SELECT {columns} FROM {table_name}"

        cursor = self.conn.cursor()
        cursor.execute(query)

        rows = cursor.fetchall()
        if rows:
            return [dict(row) for row in rows]
        return None

    def delete_from_obj(self, table_name: str, value, field: str = 'id'):
        """
        Универсальная функция удалит объект из таблицы по значению его поля.
        Возвращает True, если объект был удален, и False, если объект не найден.
        """
        with self.conn:
            self.conn.execute("PRAGMA foreign_keys = ON;")
            cursor = self.conn.cursor()

            cursor.execute(f"DELETE FROM {table_name} WHERE {field} = ?", (value,))
            self.conn.commit()

            if cursor.rowcount > 0:
                return True
            return False