import json

from typing import Optional
from aiogram import Dispatcher
from aiogram.fsm.storage.redis import RedisStorage
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncEngine
from dotenv import load_dotenv, get_key as gk, dotenv_values
from redis.asyncio.client import Redis

from .custom_bot import CustomBot, EmptyBot
from .exceptions import DotenvFileNotFoundError, DotenvVariableRequiredError


class ProjectSettings:
    __instance = None
    __dotenv_loaded: bool = False
    LOGGING_LEVEL: int = None
    BOT_TOKEN: Optional[str] = None
    DATABASE_MANAGMENT_SYSTEM: str = None
    DATABASE_MANAGMENT_SYSTEM_ASYNC_DRIVER: str = None
    DATABASE_NAME: str = None
    DATABASE_USER: str = None
    DATABASE_PASSWORD: str = None
    HOST: str = None
    PORT: str = None
    SEND_REPORT: bool = None
    ADMIN_PANEL_LOGIN: Optional[str]
    ADMIN_PANEL_PASSWORD: Optional[str]
    JWT_SECRET: Optional[str]
    bot: Optional[CustomBot] = EmptyBot()
    dispatcher: Optional[Dispatcher] = None
    ENGINE: AsyncEngine = None
    bot_async_sessionmaker: async_sessionmaker
    LOGGER_ASYNC_SESSIONMAKER: async_sessionmaker
    ADMIN_PANEL_ASYNC_SESSION_MAKER: async_sessionmaker

    def __new__(cls, *args, **kwargs):
        if cls.__instance is None:
            cls.__instance = super().__new__(cls, *args, **kwargs)
        return cls.__instance

    @classmethod
    def init(cls, v_in_s_dotenv_path: str = ".env"):
        if cls.__dotenv_loaded is False:
            bool_loaded = load_dotenv(v_in_s_dotenv_path)
            if bool_loaded is True:
                cls._dotenv_file = v_in_s_dotenv_path
                cls.load_project_settings()
                cls.__dotenv_loaded = True
            else:
                raise DotenvFileNotFoundError("Необходимы файлы .env")

            if isinstance(cls.BOT_TOKEN, str):
                cls.bot = CustomBot(cls.BOT_TOKEN)
                cls.shared_redis = Redis(host="127.0.0.1")
                cls.dispatcher = Dispatcher(storage=RedisStorage(redis=cls.shared_redis))
            
            cls.ENGINE = create_async_engine(
                url = URL.create(
                    drivername=f"{cls.DATABASE_MANAGMENT_SYSTEM}+{cls.DATABASE_MANAGMENT_SYSTEM_ASYNC_DRIVER}",
                    username=cls.DATABASE_USER,
                    password=cls.DATABASE_PASSWORD,
                    database=cls.DATABASE_NAME,
                    host="localhost"
                ),
                pool_pre_ping=True,
                json_serializer=lambda obj: json.dumps(obj, ensure_ascii=False)
            )
            cls.bot_async_sessionmaker = async_sessionmaker(cls.ENGINE, expire_on_commit=False)
            cls.LOGGER_ASYNC_SESSIONMAKER = async_sessionmaker(cls.ENGINE, expire_on_commit=True)

    @classmethod
    def load_project_settings(cls):
        cls.env = dotenv_values(cls._dotenv_file)
        cls.BOT_TOKEN = cls.load_var("BOT_TOKEN", True)
        cls.DATABASE_MANAGMENT_SYSTEM = cls.load_var("DATABASE_MANAGEMENT_SYSTEM")
        cls.DATABASE_MANAGMENT_SYSTEM_ASYNC_DRIVER = cls.load_var("DATABASE_MANAGEMENT_SYSTEM_ASYNC_DRIVER")
        cls.DATABASE_NAME = cls.load_var("DATABASE_NAME")
        cls.DATABASE_USER = cls.load_var("DATABASE_USER")
        cls.DATABASE_PASSWORD = cls.load_var("DATABASE_PASSWORD")
        cls.HOST = cls.load_var("HOST")
        cls.PORT = int(cls.load_var("PORT"))
        cls.SEND_REPORT = True
        cls.ADMIN_PANEL_LOGIN = cls.load_var("ADMIN_PANEL_LOGIN", True)
        cls.ADMIN_PANEL_PASSWORD = cls.load_var("ADMIN_PANEL_PASSWORD", True)
        cls.JWT_SECRET = cls.load_var("JWT_SECRET", True)

    @classmethod
    def load_var(cls, v_in_s_key: str, v_in_bool_optional: bool = False):
        value = gk(cls._dotenv_file, v_in_s_key)
        if value is None and v_in_bool_optional is False:
            raise DotenvVariableRequiredError(f"Необходима переменная в .env - {v_in_s_key}")
        return value

    @classmethod
    def set_logging_level(cls, v_in_level: int):
        cls.LOGGING_LEVEL = v_in_level

    @classmethod
    def set_send_report(cls, v_in_send_report: bool):
        cls.SEND_REPORT = v_in_send_report

    @classmethod
    def setup_admin_panel_async_sessionmaker(cls):
        cls.ADMIN_PANEL_ASYNC_SESSION_MAKER = async_sessionmaker(cls.ENGINE)
