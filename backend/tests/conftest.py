import pytest
from app import app as flask_app
from database import db

@pytest.fixture
def app():
    # Налаштовуємо Flask для тестування з тимчасовою базою в оперативній пам'яті
    flask_app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False
    })

    # Створюємо контекст додатка
    with flask_app.app_context():
        # Створюємо всі таблиці у порожній тестовій базі
        db.create_all()
        yield flask_app
        # Після виконання тесту - видаляємо базу
        db.session.remove()
        db.drop_all()