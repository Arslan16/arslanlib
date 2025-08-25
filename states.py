from aiogram.fsm.state import StatesGroup, State


class DateSelection(StatesGroup):
    start_date = State()
    end_date = State()


class AdminState(StatesGroup):
    admin = State()
    choose_newsletter_type = State()
    photo_newsletter_type = State()
    video_newsletter_type = State()
    video_note_newsletter_type = State()
    document_newsletter_type = State()
    audio_newsletter_type = State()
    voice_newsletter_type = State()
    text_newsletter_type = State()
    newsletter_links = State()
    newsletter_link_title = State()
    newsletter_text = State()
