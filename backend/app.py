import os
from flask import Flask
from celery import Celery

app = Flask(__name__)

# Підтягуємо змінні оточення (або використовуємо дефолтні для локальної розробки)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres_password@db:5432/vento_rosso')
app.config['CELERY_BROKER_URL'] = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
app.config['CELERY_RESULT_BACKEND'] = os.getenv('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')

# Ініціалізація Celery (саме цей об'єкт шукає наш worker у docker-compose)
celery_app = Celery(app.name, broker=app.config['CELERY_BROKER_URL'])
celery_app.conf.update(app.config)

@app.route('/api/health', methods=['GET'])
def health_check():
    return {"status": "ok", "message": "Vento Rosso API is running, and containers are connected!"}, 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)