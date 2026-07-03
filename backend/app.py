import os
from flask import Flask
from celery import Celery
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager

from database import db

import models

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres_password@db:5432/vento_rosso')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.config['CELERY_BROKER_URL'] = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
app.config['CELERY_RESULT_BACKEND'] = os.getenv('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')

# Конфігурація JWT
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'super-secret-vento-key-change-in-prod')
jwt = JWTManager(app)

# Ініціалізація бд та міграцій
db.init_app(app)
migrate = Migrate(app, db)

# Ініціалізація CELERY
celery_app = Celery(app.name, broker=app.config['CELERY_BROKER_URL'])
celery_app.conf.update(app.config)

# Реєстрація Blueprint для авторизації
from routes.auth import auth_bp
app.register_blueprint(auth_bp, url_prefix='/api/auth')

# Реєстрація Blueprint для адмінки
from routes.admin import admin_bp
app.register_blueprint(admin_bp, url_prefix='/api/admin')

# Реєстрація Blueprint для публічного клієнтського API
from routes.client import client_bp
app.register_blueprint(client_bp, url_prefix='/api')

@app.route('/api/health', methods=['GET'])
def health_check():
    return {"status": "ok", "message": "Vento Rosso API is running, and containers are connected!"}, 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)