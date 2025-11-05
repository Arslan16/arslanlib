from .handlers.admin_handlers import admin_rt
from .handlers.authorization_handlers import authorization_rt
from .init_settings import AdminPanelProjectSettings
from .main import setup_admin_panel
from .config import (
    STATIC_FILES,
    TEMPLATES
)

__all__ = [
    "AdminPanelProjectSettings",
    "admin_rt",
    "authorization_rt",
    "setup_admin_panel",
    "STATIC_FILES",
    "TEMPLATES"
]
