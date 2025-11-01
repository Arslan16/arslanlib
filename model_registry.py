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
        self.russian_field_names: dict[str, str] = {}
        self.russian_tablenames: dict[str, str] = {}
        self.reverse_russian_field_names: dict[str, str] = {}

    def register(self, cls):
        name = cls.__tablename__
        if name in self._storage:
            raise ValueError(f"Модель '{name}' уже зарегистрирована")
        self._storage[name] = cls
        return cls

    def __getattr__(self, name: str):
        if name not in self._storage:
            raise TableNotRegistredError(
                f"Модель '{name}' не зарегестрирована! Используйте @models_registrator.register"
            )
        model = self._storage.get(name)
        logger.debug(f"{name=} {model=}")
        return model

    def is_table_exists(self, name: str):
        return name in self._storage

    def setup_fileds_translations(self, v_in_dict_translations: dict[str, str]):
        self.russian_field_names.update(v_in_dict_translations)

    def setup_tables_translations(self, v_in_dict_translations: dict[str, str]):
        self.russian_tablenames.update(v_in_dict_translations)
    
    def setup_reverse_russian_field_names(self):
        self.reverse_russian_field_names = {v : k for k, v in self.russian_field_names.items()}


# 📦 Глобальное хранилище моделей
models_registrator = ModelRegistry()
