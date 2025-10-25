from ...custom_logger import logger
from .admin import G4F_CLIENT, NEURO_MODELS


async def ask_g4f(v_in_s_prompt: str):
    logger.info(f"ask_g4f {v_in_s_prompt=}")
    response = await G4F_CLIENT.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": v_in_s_prompt}])
    return response.choices[0].message.content


async def ask_chatgpt(v_in_s_prompt: str):
    ...


async def ask(v_in_s_prompt: str, v_in_s_mode: str):
    if v_in_s_mode == NEURO_MODELS.chatgpt:
        return await ask_chatgpt(v_in_s_prompt)
    else:
        return await ask_g4f(v_in_s_prompt)
