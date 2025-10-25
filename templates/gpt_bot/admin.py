try:
    from g4f import AsyncClient
except ImportError as exc:
    raise ImportError(
        "Package `g4f` need to be installed. Use pip install g4f[full]"
    ) from exc


G4F_CLIENT = AsyncClient()


class NEURO_MODELS:
    g4f = "g4f"
    chatgpt = "chatgpt"
