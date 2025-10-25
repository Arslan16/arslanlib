## 25.10.25

1. Все файлы перенесены из SharafutdinovaBot
2. Добавлен DebugMiddleware из ФЛ
3. Добавлены методы `set_logging_level` и `set_send_report` в `init_settings.ProjectSettings`
4. По всему проекту произведен рефакторинг при помощи `ruff`, число ошибок снижено с 600+ до 20
5. Удалены из `database_utils` функции связанные с рефералами, так как они дублируют код в `templates.referal_bot.database_utils`

