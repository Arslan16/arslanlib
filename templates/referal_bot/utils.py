from ...init_settings import bot


def generate_referal_link(v_in_i_user_id: int) -> str:
    return f"https://{bot.info.username}?start={v_in_i_user_id}"

