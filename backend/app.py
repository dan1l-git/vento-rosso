import os
from flask import Flask, request, jsonify
from celery import Celery
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO

from database import db

import models

def make_celery(app):
    """
    Створює екземпляр Celery та прив'язує його до конфігурації Flask.
    Головна фішка: перевизначення класу Task, щоб кожна задача
    виконувалась всередині контексту Flask (app.app_context).
    Це дозволить Celery-воркеру вільно читати/писати в базу даних через SQLAlchemy.
    """
    celery = Celery(
        app.import_name,
        broker=os.environ.get('CELERY_BROKER_URL', 'redis://redis:6379/0'),
        backend=os.environ.get('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')
    )
    celery.conf.update(app.config)

    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres_password@db:5432/vento_rosso')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.config['CELERY_BROKER_URL'] = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
app.config['CELERY_RESULT_BACKEND'] = os.getenv('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')

# Конфігурація JWT
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'super-secret-vento-key-change-in-prod')
jwt = JWTManager(app)

socketio = SocketIO(app, cors_allowed_origins="*")

# Ініціалізація бд та міграцій
db.init_app(app)
migrate = Migrate(app, db)

celery_app = make_celery(app)
import tasks

@socketio.on('connect')
def handle_connect():
    print("✅ Фронтенд успішно підключився до WebSocket!")

@socketio.on('disconnect')
def handle_disconnect():
    print("❌ Фронтенд відключився від WebSocket")

# Реєстрація Blueprint для авторизації
from routes.auth import auth_bp
app.register_blueprint(auth_bp, url_prefix='/api/auth')

# Реєстрація Blueprint для адмінки
from routes.admin import admin_bp
app.register_blueprint(admin_bp, url_prefix='/api/admin')

# Реєстрація Blueprint для публічного клієнтського API
from routes.client import client_bp
app.register_blueprint(client_bp, url_prefix='/api')

# Реєстрація Blueprint для аналітики
from routes.analytics import analytics_bp
app.register_blueprint(analytics_bp)

@app.route('/api/health', methods=['GET'])
def health_check():
    return {"status": "ok", "message": "Vento Rosso API is running, and containers are connected!"}, 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)