import os
import requests
import logging

logger = logging.getLogger(__name__)


class TelegramService:
    """Сервіс для взаємодії з Telegram Bot API"""

    BASE_URL = "https://api.telegram.org/bot"

    @classmethod
    def send_message(cls, chat_id: str, text: str) -> bool:
        """
        Відправляє текстове повідомлення у вказаний чат.
        """
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not token:
            logger.error("TELEGRAM_BOT_TOKEN не знайдено у змінних середовища.")
            return False

        url = f"{cls.BASE_URL}{token}/sendMessage"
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
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not token:
            logger.error("TELEGRAM_BOT_TOKEN не знайдено.")
            return False

        url = f"{cls.BASE_URL}{token}/sendDocument"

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