from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..config import TEMPLATES
from ..schemas import LoginDataModel
from ..utils import create_access_token
from ..init_settings import AdminPanelProjectSettings


authorization_rt = APIRouter()
"Роутер отвечающий за обработку запросов для администратора"


@authorization_rt.get("/", name="login")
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


@authorization_rt.post("/")
async def login_post_hander(request: Request):
    try:
        data = await request.json()
        data = LoginDataModel(**data)
    except Exception:
        return JSONResponse({"redirect": "/login"}, 401)

    if data.login == AdminPanelProjectSettings.ADMIN_PANEL_LOGIN:
        if data.password == AdminPanelProjectSettings.ADMIN_PANEL_PASSWORD:
            token = create_access_token({"sub": data.login})
            response = JSONResponse({"message": "ok"})
            response.set_cookie(
                key="access_token",
                value=token,
                httponly=True,
                max_age=30 * 60,
                samesite="lax"
            )
            return response

    return JSONResponse({"error": "Wrong login or Password"}, 401)
