from .handlers.admin_handlers import admin_rt
from .handlers.authorization_handlers import authorization_rt
from .main import setup_admin_panel
from .config import (
    STATIC_FILES,
    TEMPLATES
)

__all__ = [
    "admin_rt",
    "authorization_rt",
    "setup_admin_panel",
    "STATIC_FILES",
    "TEMPLATES"
]
