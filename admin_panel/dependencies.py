import jwt

from fastapi import Request
from fastapi.exceptions import HTTPException

from collections.abc import AsyncGenerator
from typing import Any

import jwt.exceptions

from .config import FASTAPI_ASYNC_SESSIONMAKER
from .utils import decode_access_token


async def async_session_generator() -> AsyncGenerator[Any, Any]:
    "Генератор сессии с базой данных. Одна сессия на 1 запрос"
    async with FASTAPI_ASYNC_SESSIONMAKER() as session:
        yield session


# В вашей функции get_current_user можно использовать так:
def get_current_user(request: Request):
    """
    Получает текущего пользователя из JWT токена в cookie
    """
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Missing token")
    
    try:
        payload = decode_access_token(token)
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except jwt.exceptions.JWTException:
        raise HTTPException(status_code=401, detail="Invalid token")
