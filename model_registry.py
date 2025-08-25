from loguru import logger

from .exceptions import TableNotRegistredError


class ModelRegistry:
    """Хранилище зарегистрированных моделей проекта."""
    __instance = None
    
    def __new__(cls):
        if cls.__instance is None:
            cls.__instance = super().__new__(cls)
        return cls.__instance

    def __init__(self):
        self._storage = {}

    def register(self, cls):
        name = cls.__tablename__
        if name in self._storage.keys():
            raise ValueError(f"Модель '{name}' уже зарегистрирована")
        self._storage[name] = cls
        return cls

    def __getattr__(self, name: str):
        if name not in self._storage.keys():
            raise TableNotRegistredError(f"Модель '{name}' не зарегестрирована! Используйте @models_registrator.register")
        model = self._storage.get(name)
        logger.debug(f"{name=} {model=}")
        return model
    
    def is_table_exists(self, name: str):
        if name in self._storage.keys():
            return True
        return False

# 📦 Глобальное хранилище моделей
models_registrator = ModelRegistry()
