from aiogram.types import ContentType

from .init_settings import ProjectSettings


dict_bot_methods = {
    ContentType.TEXT: ProjectSettings.bot.send_message,
    ContentType.AUDIO: ProjectSettings.bot.send_audio,
    ContentType.VIDEO: ProjectSettings.bot.send_video,
    ContentType.DOCUMENT: ProjectSettings.bot.send_document,
    ContentType.PHOTO: ProjectSettings.bot.send_photo,
    ContentType.VOICE: ProjectSettings.bot.send_voice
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
