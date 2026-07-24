import logging
import os
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending email messages via SMTP."""

    @classmethod
    def _get_smtp_credentials(cls) -> Optional[Tuple[str, int, str, str, str]]:
        """
        Responsible exclusively for gathering and validating environment variables for SMTP.
        Returns a tuple (server, port, user, password, sender) or None.
        """
        smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
        smtp_port = int(os.environ.get("SMTP_PORT", 587))
        smtp_user = os.environ.get("SMTP_USERNAME")
        smtp_pass = os.environ.get("SMTP_PASSWORD")
        sender_email = os.environ.get("SENDER_EMAIL", smtp_user)

        if not smtp_user or not smtp_pass:
            logger.error("SMTP credentials are not configured in environment variables.")
            return None

        return smtp_server, smtp_port, smtp_user, smtp_pass, sender_email

    @classmethod
    def _build_base_message(cls, sender_email: str, to_email: str, subject: str, body_html: str) -> MIMEMultipart:
        """
        Responsible exclusively for forming the base message container (headers + body).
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
        Responsible exclusively for reading a file from the disk and attaching it to the message.
        """
        try:
            with open(file_path, 'rb') as f:
                part = MIMEApplication(f.read(), Name=os.path.basename(file_path))
                part['Content-Disposition'] = f'attachment; filename="{os.path.basename(file_path)}"'
                msg.attach(part)
            return True
        except Exception as e:
            logger.error(f"Error reading file for email attachment: {e}")
            return False

    @classmethod
    def send_contract(cls, to_email: str, subject: str, body_html: str, pdf_path: str) -> bool:
        """
        Orchestrator method. Manages the assembly process and sends the email via SMTP.
        """
        # 1. Get credentials
        credentials = cls._get_smtp_credentials()
        if not credentials:
            return False
        smtp_server, smtp_port, smtp_user, smtp_pass, sender_email = credentials

        # 2. Build the email
        msg = cls._build_base_message(sender_email, to_email, subject, body_html)

        # 3. Attach the file
        if not cls._attach_document(msg, pdf_path):
            return False

        # 4. Send
        try:
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            logger.info(f"Email with contract successfully sent to {to_email}")
            return True
        except Exception as e:
            logger.error(f"SMTP connection/sending error: {e}")
            return False