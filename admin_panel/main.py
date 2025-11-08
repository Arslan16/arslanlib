from fastapi import FastAPI
from loguru import logger

from .init_settings import AdminPanelProjectSettings
from .handlers.admin_handlers import admin_rt
from .handlers.authorization_handlers import authorization_rt
from .config import STATIC_FILES


def setup_admin_panel(v_in_app: FastAPI, v_in_prefix: str = "/admin", v_in_s_dotenv_path: str = ".env"):
    v_in_app.include_router(admin_rt, prefix=v_in_prefix)
    v_in_app.include_router(authorization_rt, prefix="/login")
    v_in_app.mount("/static", STATIC_FILES, "static")
    AdminPanelProjectSettings.init(v_in_s_dotenv_path)
    logger.info(f"Админ панель подключена! {v_in_app.root_path=} Префикс: {v_in_prefix}")
