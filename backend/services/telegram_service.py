import os
import requests
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class TelegramService:
    """Сервіс для взаємодії з Telegram Bot API"""

    BASE_URL = "https://api.telegram.org/bot"

    @classmethod
    def _get_api_url(cls, endpoint: str) -> Optional[str]:
        """
        Внутрішній допоміжний метод для отримання токена та формування фінального URL.
        """
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not token:
            logger.error("TELEGRAM_BOT_TOKEN не знайдено у змінних середовища.")
            return None

        return f"{cls.BASE_URL}{token}/{endpoint}"

    @classmethod
    def send_message(cls, chat_id: str, text: str) -> bool:
        """
        Відправляє текстове повідомлення у вказаний чат.
        """
        url = cls._get_api_url("sendMessage")
        if not url:
            return False

        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML"  # Дозволяє використовувати <b> та <i> теги у тексті
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"Повідомлення успішно відправлено в чат {chat_id}")
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Помилка відправки в Telegram: {e}")
            return False

    @classmethod
    def send_document(cls, chat_id: str, document_path: str, caption: str = "") -> bool:
        """
        Відправляє фізичний файл (документ) у вказаний чат разом із текстом (caption).
        """
        url = cls._get_api_url("sendDocument")
        if not url:
            return False

        try:
            # Відкриваємо файл у режимі читання байтів (rb)
            with open(document_path, 'rb') as doc:
                files = {'document': doc}
                data = {
                    'chat_id': chat_id,
                    'caption': caption,
                    'parse_mode': 'HTML'
                }
                # timeout=20, бо відправка файлу займає більше часу, ніж звичайний текст
                response = requests.post(url, data=data, files=files, timeout=20)
                response.raise_for_status()

            logger.info(f"Документ успішно відправлено в чат {chat_id}")
            return True
        except Exception as e:
            logger.error(f"Помилка відправки документа в Telegram: {e}")
            return False