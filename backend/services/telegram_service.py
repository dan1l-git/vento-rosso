import logging
import os
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class TelegramService:
    """Service for interacting with the Telegram Bot API."""

    BASE_URL = "https://api.telegram.org/bot"

    @classmethod
    def _get_api_url(cls, endpoint: str) -> Optional[str]:
        """
        Internal helper method to fetch the token and form the final URL.
        """
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not token:
            logger.error("TELEGRAM_BOT_TOKEN not found in environment variables.")
            return None

        return f"{cls.BASE_URL}{token}/{endpoint}"

    @classmethod
    def send_message(cls, chat_id: str, text: str) -> bool:
        """
        Sends a text message to the specified chat.
        """
        url = cls._get_api_url("sendMessage")
        if not url:
            return False

        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML"  # Allows using <b> and <i> tags in the text
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"Message successfully sent to chat {chat_id}")
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Error sending to Telegram: {e}")
            return False

    @classmethod
    def send_document(cls, chat_id: str, document_path: str, caption: str = "") -> bool:
        """
        Sends a physical file (document) to the specified chat along with a text caption.
        """
        url = cls._get_api_url("sendDocument")
        if not url:
            return False

        try:
            # Open the file in binary read mode (rb)
            with open(document_path, 'rb') as doc:
                files = {'document': doc}
                data = {
                    'chat_id': chat_id,
                    'caption': caption,
                    'parse_mode': 'HTML'
                }
                # timeout=20 because sending a file takes more time than plain text
                response = requests.post(url, data=data, files=files, timeout=20)
                response.raise_for_status()

            logger.info(f"Document successfully sent to chat {chat_id}")
            return True
        except Exception as e:
            logger.error(f"Error sending document to Telegram: {e}")
            return False