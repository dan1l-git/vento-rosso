import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class EmailService:
    """Сервіс для відправки email-повідомлень через SMTP."""

    @classmethod
    def _get_smtp_credentials(cls) -> Optional[Tuple[str, int, str, str, str]]:
        """
        Відповідає виключно за збір та валідацію змінних середовища для SMTP.
        Повертає кортеж (server, port, user, password, sender) або None.
        """
        smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
        smtp_port = int(os.environ.get("SMTP_PORT", 587))
        smtp_user = os.environ.get("SMTP_USERNAME")
        smtp_pass = os.environ.get("SMTP_PASSWORD")
        sender_email = os.environ.get("SENDER_EMAIL", smtp_user)

        if not smtp_user or not smtp_pass:
            logger.error("SMTP облікові дані не налаштовані у змінних середовища.")
            return None

        return smtp_server, smtp_port, smtp_user, smtp_pass, sender_email

    @classmethod
    def _build_base_message(cls, sender_email: str, to_email: str, subject: str, body_html: str) -> MIMEMultipart:
        """
        Відповідає виключно за формування базового контейнера повідомлення (заголовки + тіло).
        """
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body_html, 'html'))
        return msg

    @classmethod
    def _attach_document(cls, msg: MIMEMultipart, file_path: str) -> bool:
        """
        Відповідає виключно за читання файлу з диска та його прикріплення до повідомлення.
        """
        try:
            with open(file_path, 'rb') as f:
                part = MIMEApplication(f.read(), Name=os.path.basename(file_path))
                part['Content-Disposition'] = f'attachment; filename="{os.path.basename(file_path)}"'
                msg.attach(part)
            return True
        except Exception as e:
            logger.error(f"Помилка читання файлу для email-вкладення: {e}")
            return False

    @classmethod
    def send_contract(cls, to_email: str, subject: str, body_html: str, pdf_path: str) -> bool:
        """
        Метод-Оркестратор. Керує процесом збірки та відправляє лист через SMTP.
        """
        # 1. Отримуємо доступи
        credentials = cls._get_smtp_credentials()
        if not credentials:
            return False
        smtp_server, smtp_port, smtp_user, smtp_pass, sender_email = credentials

        # 2. Будуємо лист
        msg = cls._build_base_message(sender_email, to_email, subject, body_html)

        # 3. Прикріплюємо файл
        if not cls._attach_document(msg, pdf_path):
            return False

        # 4. Відправляємо
        try:
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            logger.info(f"Email з договором успішно відправлено на {to_email}")
            return True
        except Exception as e:
            logger.error(f"Помилка з'єднання/відправки SMTP: {e}")
            return False