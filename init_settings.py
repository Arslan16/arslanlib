import os
import json
import logging
from aiogram import Dispatcher
from aiogram.fsm.storage.redis import RedisStorage
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from dotenv import load_dotenv, get_key as gk
from redis.asyncio.client import Redis

from .custom_bot import CustomBot
from .exceptions import *


CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_NAME = str(CURRENT_DIR).split("/")[-1]
RADIK_ID = 698923409


class ProjectSettings:
    __instance = None
    __dotenv_loaded: bool = False
    LOGGING_LEVEL = logging.DEBUG
    BOT_TOKEN: str
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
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
        self.LOGGING_LEVEL = logging.DEBUG
        self.BOT_TOKEN = self.load_var("BOT_TOKEN")
        self.DB_NAME = self.load_var("DB_NAME")
        self.DB_USER = self.load_var("DB_USER")
        self.DB_PASSWORD = self.load_var("DB_PASSWORD")
        self.HOST = self.load_var("HOST")
        self.PORT = self.load_var("PORT")
        self.SEND_REPORT = True

    def load_var(self, v_in_s_key: str):
        value = gk(self._dotenv_file, v_in_s_key)
        if value is None:
            raise DotenvVariableRequiredError(f"Необходима переменная в .env | .env.test - {v_in_s_key}")
        return value

project_settings = ProjectSettings()

bot = CustomBot(project_settings.BOT_TOKEN)
shared_redis = Redis(host="localhost")
dispatcher = Dispatcher(storage=RedisStorage(redis=shared_redis))
ENGINE = create_async_engine(
    f"postgresql+asyncpg://{project_settings.DB_USER}:{project_settings.DB_PASSWORD}@localhost/{project_settings.DB_NAME}",
    pool_pre_ping=True,
    json_serializer=lambda obj: json.dumps(obj, ensure_ascii=False)
    #echo=True if LOGGING_LEVEL == logging.DEBUG else False
)
bot_async_sessionmaker = async_sessionmaker(ENGINE, expire_on_commit=False) 
