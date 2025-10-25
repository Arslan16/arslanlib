from aiogram.types import ContentType

from .init_settings import bot


dict_bot_methods = {
    ContentType.TEXT: bot.send_message,
    ContentType.AUDIO: bot.send_audio,
    ContentType.VIDEO: bot.send_video,
    ContentType.DOCUMENT: bot.send_document,
    ContentType.PHOTO: bot.send_photo,
    ContentType.VOICE: bot.send_voice
}


dict_russian_content_types = {
    ContentType.TEXT : "Текст",
    ContentType.PHOTO: "Фото",
    ContentType.AUDIO: "Аудио",
    ContentType.VIDEO: "Видео",
    ContentType.DOCUMENT: "Документ/Файл",
    ContentType.VOICE: "Голосовое",
    ContentType.VIDEO_NOTE: "Видеосообщение"
}
