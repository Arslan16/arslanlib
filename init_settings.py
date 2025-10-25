import json

from aiogram import Dispatcher
from aiogram.fsm.storage.redis import RedisStorage
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from dotenv import load_dotenv, get_key as gk
from redis.asyncio.client import Redis

from .custom_bot import CustomBot
from .exceptions import DotenvFileNotFoundError, DotenvVariableRequiredError


class ProjectSettings:
    __instance = None
    __dotenv_loaded: bool = False
    LOGGING_LEVEL: int
    BOT_TOKEN: str
    DATABASE_MANAGMENT_SYSTEM: str
    DATABASE_MANAGMENT_SYSTEM_ASYNC_DRIVER: str
    DATABASE_NAME: str
    DATABASE_USER: str
    DATABASE_PASSWORD: str
    HOST: str
    PORT: str
    SEND_REPORT: bool

    def __new__(cls, *args, **kwargs):
        if cls.__instance is None:
            cls.__instance = super().__new__(cls, *args, **kwargs)
        return cls.__instance

    def __init__(self, v_in_s_dotenv_path: str = ".env"):
        if self.__dotenv_loaded is False:
            bool_loaded = load_dotenv(v_in_s_dotenv_path)
            if bool_loaded is True:
                self._dotenv_file = v_in_s_dotenv_path
                self.load_project_settings()
                self.__dotenv_loaded = True
            else:
                raise DotenvFileNotFoundError("Необходимы файлы .env")

    def load_project_settings(self):
        self.BOT_TOKEN = self.load_var("BOT_TOKEN")
        self.DATABASE_MANAGMENT_SYSTEM = self.load_var("DATABASE_MANAGEMENT_SYSTEM")
        self.DATABASE_MANAGMENT_SYSTEM_ASYNC_DRIVER = self.load_var("DATABASE_MANAGEMENT_SYSTEM_ASYNC_DRIVER")
        self.DATABASE_NAME = self.load_var("DATABASE_NAME")
        self.DATABASE_USER = self.load_var("DATABASE_USER")
        self.DATABASE_PASSWORD = self.load_var("DATABASE_PASSWORD")
        self.HOST = self.load_var("HOST")
        self.PORT = int(self.load_var("PORT"))
        self.SEND_REPORT = True

    def load_var(self, v_in_s_key: str):
        value = gk(self._dotenv_file, v_in_s_key)
        if value is None:
            raise DotenvVariableRequiredError(f"Необходима переменная в .env - {v_in_s_key}")
        return value

    def set_logging_level(self, v_in_level: int):
        self.LOGGING_LEVEL = v_in_level

    def set_send_report(self, v_in_send_report: bool):
        self.SEND_REPORT = v_in_send_report


project_settings = ProjectSettings()

bot = CustomBot(project_settings.BOT_TOKEN)
shared_redis = Redis(host="127.0.0.1")
dispatcher = Dispatcher(storage=RedisStorage(redis=shared_redis))
ENGINE = create_async_engine(
    url = URL.create(
        drivername=f"{project_settings.DATABASE_MANAGMENT_SYSTEM}+{project_settings.DATABASE_MANAGMENT_SYSTEM_ASYNC_DRIVER}",
        username=project_settings.DATABASE_USER,
        password=project_settings.DATABASE_PASSWORD,
        database=project_settings.DATABASE_NAME,
        host="localhost"
    ),
    pool_pre_ping=True,
    json_serializer=lambda obj: json.dumps(obj, ensure_ascii=False)
)
bot_async_sessionmaker = async_sessionmaker(ENGINE, expire_on_commit=False)
