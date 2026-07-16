from app import celery_app
from services.telegram_service import TelegramService
from services.pdf_service import PDFService
from services.email_service import EmailService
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

@celery_app.task
def generate_contract_pdf_task(order_id: int, client_name: str, car_name: str, total_price: float) -> str:
    """
    Таска 1: Тільки генерує PDF. Вона нічого не знає про Telegram.
    Повертає шлях до згенерованого файлу.
    """
    # Генеруємо файл і повертаємо шлях до нього
    pdf_filepath = PDFService.generate_contract(
        order_id=order_id,
        client_name=client_name,
        car_name=car_name,
        total_price=total_price
    )
    return pdf_filepath

@celery_app.task(bind=True, max_retries=3)
def send_pdf_to_telegram_task(self, pdf_filepath: str, order_id: int):
    """
    Таска 2: Тільки відправляє готовий файл. Вона не знає, як і де він створювався.
    Приймає шлях до файлу першим аргументом (він автоматично прилетить з попередньої таски в ланцюжку).
    """
    chat_id = os.environ.get("ADMIN_TELEGRAM_CHAT_ID")

    caption = f"📄 Договір купівлі-продажу для замовлення <b>#{order_id}</b> згенеровано."
    success = TelegramService.send_document(chat_id, pdf_filepath, caption)

    # Якщо помилка мережі — пробуємо ще раз відправити ТОЙ САМИЙ файл.
    if not success:
        raise self.retry(countdown=60)

    return f"Contract for Order #{order_id} successfully sent to Telegram."

@celery_app.task(bind=True, max_retries=3)
def send_pdf_via_email_task(self, pdf_filepath: str, order_id: int, client_email: str):
    """
    Таска 3: Відправляє готовий файл на email клієнта.
    Першим аргументом також отримує шлях до PDF від попередньої таски в ланцюжку.
    """
    subject = f"Офіційний договір купівлі-продажу | Замовлення #{order_id}"

    body_html = f"""
    <html>
        <body style="font-family: Arial, sans-serif; color: #333;">
            <h2 style="color: #d97706;">Вітаємо! Ваш автомобіль Vento Rosso готовий до видачі.</h2>
            <p>Офіційний договір для вашого замовлення <b>#{order_id}</b> прикріплено до цього листа.</p>
            <p>Будь ласка, ознайомтеся з документом перед візитом до дилерського центру.</p>
            <hr>
            <p style="font-size: 12px; color: #666;">З повагою,<br>Команда Vento Rosso</p>
        </body>
    </html>
    """

    success = EmailService.send_contract(client_email, subject, body_html, pdf_filepath)

    if not success:
        raise self.retry(countdown=60)

    return f"Contract for Order #{order_id} successfully sent to Email."