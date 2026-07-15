from app import celery_app
from services.telegram_service import TelegramService
import os


@celery_app.task(bind=True, max_retries=3)
def send_order_status_notification(self, order_id: int, status: str, client_name: str):
    """
    Фонова задача для відправки сповіщення про зміну статусу замовлення.
    Автоматично робить 3 спроби (retries) у разі помилки мережі.
    """
    chat_id = os.environ.get("ADMIN_TELEGRAM_CHAT_ID")

    text = (
        f"🔔 <b>Оновлення статусу замовлення!</b>\n\n"
        f"🚗 Замовлення <b>#{order_id}</b>\n"
        f"👤 Клієнт: {client_name}\n"
        f"🛠 Новий статус: <b>{status}</b>"
    )

    success = TelegramService.send_message(chat_id, text)

    # Якщо сталася помилка мережі, просимо Celery спробувати ще раз через 60 секунд
    if not success:
        raise self.retry(countdown=60)

    return f"Notification sent for Order #{order_id}"