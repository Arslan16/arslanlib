from pathlib import Path

from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import async_sessionmaker

from ..init_settings import ProjectSettings


CURRENT_DIR: Path = Path(__file__).resolve().parent
"Абсолютный путь к текущей папке"

STATIC_FILES: StaticFiles  = StaticFiles(directory=CURRENT_DIR / "static")
"Путь к папке, в которой лежат статичные файлы(css/js)"

TEMPLATES: Jinja2Templates = Jinja2Templates(directory=CURRENT_DIR / "templates")
"Путь к папке, в которой лежат шаблоны страниц(html)"

FASTAPI_ASYNC_SESSIONMAKER = async_sessionmaker(ProjectSettings.ENGINE, expire_on_commit=False)
"Специализированная для FastAPI асинхронная фабрика сессий БД. При вызове создает сессию"
