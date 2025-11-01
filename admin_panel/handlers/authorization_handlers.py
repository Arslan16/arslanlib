from fastapi import APIRouter, Request

from ..config import TEMPLATES


authorization_rt = APIRouter()
"Роутер отвечающий за обработку запросов для администратора"


@authorization_rt.get("/")
async def login_get_handler(
    request: Request
):
    """
    Обрабатывает GET-запрос на страницу входа в админ панель и возможностью перейти к регистрации.

    Args:
        request (Request): Текущий HTTP-запрос (FastAPI).

    Returns:
        TemplateResponse: HTML-страница с полями ввода логина и пароля, для авторизации
    """
    return TEMPLATES.TemplateResponse(request, "login.html")
