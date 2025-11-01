from fastapi import FastAPI
from loguru import logger

from .handlers.admin_handlers import admin_rt


def setup_admin_panel(v_in_app: FastAPI, v_in_prefix: str = "/admin"):
    v_in_app.include_router(admin_rt, prefix=v_in_prefix)
    logger.info(f"Админ панель подключена! Префикс: {v_in_prefix}")

