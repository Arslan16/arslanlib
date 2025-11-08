from typing import Optional

from sqlalchemy.ext.asyncio import async_sessionmaker
from dotenv import get_key as gk, load_dotenv

from ..init_settings import ProjectSettings
from ..exceptions import DotenvFileNotFoundError, DotenvVariableRequiredError


class AdminPanelProjectSettings(ProjectSettings):
    __instance = None
    __dotenv_loaded: bool = False
    ADMIN_PANEL_LOGIN: Optional[str]
    ADMIN_PANEL_PASSWORD: Optional[str]
    JWT_SECRET: Optional[str]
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

    @classmethod
    def load_project_settings(cls):
        cls.ADMIN_PANEL_LOGIN = cls.load_var("ADMIN_PANEL_LOGIN", True)
        cls.ADMIN_PANEL_PASSWORD = cls.load_var("ADMIN_PANEL_PASSWORD", True)
        cls.JWT_SECRET = cls.load_var("JWT_SECRET", True)
        cls.setup_admin_panel_async_sessionmaker()

    @classmethod
    def load_var(cls, v_in_s_key: str, v_in_bool_optional: bool = False):
        value = gk(cls._dotenv_file, v_in_s_key)
        if value is None and v_in_bool_optional is False:
            raise DotenvVariableRequiredError(f"Необходима переменная в .env - {v_in_s_key}")
        return value

    @classmethod
    def setup_admin_panel_async_sessionmaker(cls):
        cls.ADMIN_PANEL_ASYNC_SESSION_MAKER = async_sessionmaker(cls.ENGINE)
