from aiogram import Router
from collections.abc import Callable


class CustomQuestionRouter(Router):
    finish_question_handler: Callable

    def register_finish_question_handler(self, v_in_callable_funcion):
        self.finish_question_handler = v_in_callable_funcion
