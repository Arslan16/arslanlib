from .exceptions import TableNotRegistredError


class ModelRegistry:
    """Хранилище зарегистрированных моделей проекта."""
    def __init__(self):
        self._storage = {}

    def register(self, cls):
        name = cls.__name__
        if name in self._storage.keys():
            raise ValueError(f"Модель '{name}' уже зарегистрирована")
        self._storage[name] = cls
        return cls

    def __getattr__(self, name: str):
        if name not in self._storage.keys():
            raise TableNotRegistredError(f"Модель '{name}' уже зарегистрирована")
        return self._storage.get(name)

# 📦 Глобальное хранилище моделей
models_registrator = ModelRegistry()
