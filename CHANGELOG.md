## 25.10.25 21:15

1. Все файлы перенесены из SharafutdinovaBot
2. Добавлен DebugMiddleware из ФЛ
3. Добавлены методы `set_logging_level` и `set_send_report` в `init_settings.ProjectSettings`
4. По всему проекту произведен рефакторинг при помощи `ruff`, число ошибок снижено с 600+ до 20
5. Удалены из `database_utils` функции связанные с рефералами, так как они дублируют код в `templates.referal_bot.database_utils`


## 25.10.25 21:40

1. Поправлен импорт из `custom_logger` в `admin_commands` 
2. Добавлен `__init__.py` в `templates`
3. В корневой `__init__.py` добавлен импорт из всех файлов


## 25.10.25 22:03

1. Добавление debug middleware перенесено перед другими мидлварями
2. Исправил логическую ошибку в `__main__` с путаницей `bot.settings` и `bot_settings`
3. Исправил подключение DebugMiddleware - стал подключать к update


## 25.10.25 22:35

1. Из таблицы `t_logs` удалена колонка `i_user_id`, так как данные дублируются в `json_data`


## 26.10.25 21:22

1. Добавил в `main.start_project` `allowed_updates=dispatcher.resolve_used_update_types()`
2. Добавил форматный вывод `Update` в `custom_logger.debug_update`


## 28.10.25 16:07

1. в `custom_logger.debug_update` убрал `if` на фильтр события и добавил `try: except:`


## 29.10.25 19:38

1. Добавил метод `from_dict` для `models.ConvertedModelData` который позволяет формировать экземпляр класса из словаря


## 02.11.25 01:17

1. По приколу добавил новую админ панель, но нужно много доработок и адаптации
2. Добавил модули для работы с битрикс и prodamus в `extensions` 

Ничего не тестировал


## 02.11.25 02:22

1. Смог внедрить админ панель, но не сильно тестировал. Проблемы есть с root_path. почему то работает без него
2. `model_registry.ModelRegistry` добавил функции `setup_fileds_translations` `setup_tables_translations` `setup_reverse_russian_field_names`
3. В `models` стал регистрировать через `model_registrator` таблицы `t_logs` `t_disallowed_users`

## 04.11.25 20:23

1. Сделал `init_settings.ProjectSettings` классом-объектом и сделал в нет функцию `init` которая парсит `.env` файл или любой какой укажет программист
2. Сделал авторизацию через `jwt-token`. Также в `.env` сделал необходимым указывать SECRET KEY для JWT.
3. В `init_settings.ProjectSettings` сделал механизм опциональных значений

## 05.11.25 02:02

1. Добавил к админ панели пагинацию и выбор страницы
2. К `init_settings.ProjectSettings` добавил метод `setup_admin_panel_async_sessionmaker` который отрабатывает в `setup_admin_panel`
3. К `init_settings.ProjectSettings` добавил `LOGGER_ASYNC_SESSIONMAKER`
4. В `admin_panel.dependencies.get_current_user` сделал redirect на страницу входа при ошибке `jwt`

## 05.11.25 22:14

1. В `admin_commands.unknown_private_message_handler` добавил `try` `except` на отправку сообщения пользователю от админа и в `except` ответ админу об ошибке

## 05.11.25 23:26

1. Разделил bitrix модуль на стили deal_contact и lead + добавил bitrixurl_manager

## 05.11.25 23:38

1. Добавил переменную `env` для доступа к переменным окружения в `ProjectSettings`
2. Вернул в шаблон реферал бота выбор способа вывода

## 06.11.25 00:37

1. Добавил стилю класса `btn` свойство `width: inherit` для одинакового растягивания

## 06.11.25 01:11

1. Добавил класс `init_settings.AdminPanelProjectSettings` и перевел работу на нее в `admin_panel`
2. Добавил вызова `setup_admin_panel_async_sessionmaker` в `admin_panel.init_settings.AdminPanelProjectSettings.init`

## 06.11.25 02:44

1. В `admin_panel.templates.index.html` добавил блок `custom_buttons` для возможности добавлять свои кнопки в проекте

## 08.11.25 01:52

1. В `extensions.bitrix.lead` добавил поле `CATEGORY_ID` в curl и в анотацию
2. В `templates.referal_bot.__init__.py` дописал импорты из `handlers` `states` и `utils`
3. В `model_bases.BotMessageTableBase` установил `default=1` в `i_order_number`
4. В `admin_panel.handlers.admin_handlers.get_table_data` подправил вычисление `i_offset` чтобы выдавал результат на 1 меньше начала счета
5. В `admin_panel.handlers.admin_handlers.save_row_post_handler` поправил `keyword argument` для `update_row`
6. В `admin_panel/static/css/admin.css` установил для `th` `td` фиксированный размер и `overflow: hidden`

## 09.11.25 23:58

1. в `utils` добавил функцию-алиас `datetime_now`
2. в `extensions.bitrix.lead` добавил функцию `update_field_in_bitrix`

## 10.11.25 08:21

1. Выделил блок `core` и переписал все импорты
2. Полностью избавился от start imports

## 10.11.25 16:54

1. в `core.utils` поправил импорт `from init_settings` на `from .init_settings`
2. Добавил импорты `logger` и `private_chat` в `__init__.py` и `core.__init__.py`

## 10.11.25 19:06

1. Разработал класс `extensions.bitrix.types.Bitrix24FieldsBodyGenerator` для генерации полей под ключ `fields`
2. Разработал модуль `extensions.bitrix.universal` с одним методом `send_data_to_bitrix` который отправляет поля по `webhook_url`. А сборку `url` и `fields` выделил в классы
3. Добавил пустышки `extensions.lavatop.schemas` и `extensions.lavatop.utils`

## 11.11.25 00:00

1. в `extensions.bitrix.types` использовал `staticmethod` вместо `classmethod`. Поле `**FIELDS` сделал `ADDITION_FIELDS`

## 12.11.25 09:12 

1. Вырезал отправку данных на венеру и убрал try except ради попытки ускорения запуска

## 12.11.25 09:22

1. Вырезал `import asyncio` и `import aiohttp` из `main`
