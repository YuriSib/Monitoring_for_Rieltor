# Инициализация моделей
CREATE_ADS_TABLE = """
                CREATE TABLE IF NOT EXISTS stores (
                    id INTEGER PRIMARY KEY,
                    early_access BOOLEAN NOT NULL,
                    area TEXT NOT NULL,
                    address TEXT NOT NULL,
                    subway TEXT NOT NULL,
                    cost INTEGER NOT NULL,
                    link TEXT NOT NULL,
                    publication_time DATETIME NOT NOT NULL,
                    site TEXT NOT NULL
                );
                """

def UPDATE(table_name, set_clause, where_clause):
    return f"""
            UPDATE {table_name}
            SET {set_clause}
            WHERE {where_clause}
        """
