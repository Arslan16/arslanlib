from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from core.database_utils import (
    create_row,
    is_user_exists
)
from core.models import AdminUsersTable

from ..dependencies import async_session_generator
from ..utils import is_email_correct, is_password_correct
from ..config import TEMPLATES
from ..schemas import (
    RegistrationDataModel
)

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


@authorization_rt.get("/registration")
async def registration_get_handler(
    request: Request
):
    """
    Обрабатывает GET-запрос на страницу регистрации в админ панели и возможностью перейти к входу по логину.

    Args:
        request (Request): Текущий HTTP-запрос (FastAPI).

    Returns:
        TemplateResponse: HTML-страница с полями ввода логина и пароля, для регистрации
    """
    return TEMPLATES.TemplateResponse(request, "registration.html")


@authorization_rt.post("/registration")
async def registration_post_handler(
    data: RegistrationDataModel,
    session: AsyncSession = Depends(async_session_generator)
):
    """
    Функция:
        - Обрабатывает POST-запрос на страницу регистрации в админ панели и возможностью перейти к входу по логину.
        - При прохождении всех проверок допускает к созданному профилю в админ панели

    Args:
        request (Request): Текущий HTTP-запрос (FastAPI).

    Returns:
        (JSONResponse | RedirectResponse): json с полями `{"ok": False, "error": str}` если зарегестрировать
        пользователя не получилосьб или перенаправление на стартовую страницу админки
    """
    if s_why_email_wrong := is_email_correct(data.email):
        if s_why_password_wrong := is_password_correct(data.password):
            if await is_user_exists(data.email, session) is True:
                return JSONResponse({"ok": False, "login_error": "Пользователь с таким email уже существует"}, 400)
            else:
                i_row_id = await create_row(
                        v_in_table=AdminUsersTable,
                        v_in_dict_data={
                            AdminUsersTable.s_email.name: data.email,
                            AdminUsersTable.s_password.name: data.password
                        },
                        v_in_session=session
                    )
                if isinstance(i_row_id, int):
                    return RedirectResponse("/admin", 303)
                else:
                    return JSONResponse({"ok": False, "login_error": "Неожиданная ошибка!"}, 400)
        else:
            return JSONResponse({"ok": False, "password_error": s_why_password_wrong}, 400)
    else:
        return JSONResponse({"ok": False, "login_error": s_why_email_wrong}, 400)
