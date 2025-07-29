import aiofiles
from sqlalchemy import text
from loguru import logger

from .init_settings import bot_async_sessionmaker

async def execute_sql_from_file(v_in_s_file_path: str):
    """
    Читает SQL-запросы из файла и выполняет их поочередно через AsyncSession.

    :param session: Асинхронная сессия SQLAlchemy (AsyncSession).
    :param file_path: Путь к файлу, содержащему SQL-запросы.
    """
    try:
        # Открываем и читаем SQL-запросы из файла асинхронно с использованием aiofiles
        async with aiofiles.open(v_in_s_file_path, mode='r', encoding='utf-8') as file:
            sql = await file.read()

        if not sql.strip():
            logger.info("SQL файл пуст.")
            return None

        # Разделяем SQL на отдельные команды (по разделителю ';')
        sql_commands = sql.split('--END')
        # Очищаем пустые строки, которые могут быть созданы при разделении
        sql_commands = [command.strip() for command in sql_commands if command.strip()]

        # Выполняем каждую команду поочередно
        async with bot_async_sessionmaker() as session:  # Начинаем транзакцию
            for command in sql_commands:
                if command:
                    await session.execute(text(command))  # Выполняем каждую команду
            await session.commit()
        logger.info(f"SQL миграция успешно выполнена из файла {v_in_s_file_path}.")
        return None
    except Exception as e:
        logger.error(f"Ошибка при выполнении SQL миграции: {e}")
        return None
