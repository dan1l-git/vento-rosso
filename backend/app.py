import os

from celery import Celery
from flask import Flask, request, jsonify
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_socketio import SocketIO

from datetime import timedelta

from database import db


def make_celery(app):
    """
    Creates a Celery instance and binds it to the Flask configuration.
    Main feature: overriding the Task class so each task executes
    within the Flask application context (app.app_context).
    This allows the Celery worker to freely read/write to the database via SQLAlchemy.
    """
    celery = Celery(
        app.import_name,
        broker=app.config['CELERY_BROKER_URL'],
        backend=app.config['CELERY_RESULT_BACKEND']
    )
    celery.conf.update(app.config)

    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery


app = Flask(__name__)

# Configuration via environment variables
db_user = os.getenv('POSTGRES_USER', 'postgres')
db_password = os.getenv('POSTGRES_PASSWORD', 'postgres_password')
db_name = os.getenv('POSTGRES_DB', 'vento_rosso')

# Construct the Database URL from the environment variables
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    'DATABASE_URL',
    f"postgresql://{db_user}:{db_password}@db:5432/{db_name}"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Use REDIS_URL for Celery configuration
redis_url = os.getenv('REDIS_URL', 'redis://redis:6379/0')
app.config['CELERY_BROKER_URL'] = redis_url
app.config['CELERY_RESULT_BACKEND'] = redis_url

app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(minutes=15)


jwt = JWTManager(app)

# Explicit async_mode='threading' — the container runs `flask run` (plain
# Werkzeug dev server), not `socketio.run()`/an eventlet-patched server.
# flask-socketio auto-detects eventlet when it's importable and silently
# breaks broadcast delivery under this run command (handshake succeeds,
# but emit() never reaches connected clients) — threading mode is the
# combination flask-socketio actually supports here.
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Initialize database and migrations
db.init_app(app)
migrate = Migrate(app, db)

celery_app = make_celery(app)

# Import tasks after creating celery_app to avoid circular imports
import tasks

from containers import Container
container = Container(
    socketio=socketio,
    notify_task=tasks.send_order_status_notification,
    pdf_task=tasks.generate_contract_pdf_task,
    telegram_task=tasks.send_pdf_to_telegram_task,
    email_task=tasks.send_pdf_via_email_task,
)
app.container = container

@socketio.on('connect')
def handle_connect():
    print("✅ Frontend successfully connected to WebSocket!")

@socketio.on('disconnect')
def handle_disconnect():
    print("❌ Frontend disconnected from WebSocket")

from routes.analytics import analytics_bp
# new resource-based routes
from routes.users import users_bp
from routes.cars import cars_bp
from routes.options import options_bp
from routes.orders import orders_bp
from routes.configurator import configurator_bp
from routes.rules import rules_bp

# Register Blueprints
app.register_blueprint(analytics_bp)

# New resource-based routes
app.register_blueprint(users_bp, url_prefix='/api/users')
app.register_blueprint(cars_bp, url_prefix='/api/cars')
app.register_blueprint(options_bp, url_prefix='/api/options')
app.register_blueprint(orders_bp, url_prefix='/api/orders')
app.register_blueprint(configurator_bp, url_prefix='/api/configurator')
app.register_blueprint(rules_bp, url_prefix='/api')

@app.route('/api/health', methods=['GET'])
def health_check():
    return {"status": "ok", "message": "Vento Rosso API is running, and containers are connected!"}, 200

# Entrypoint is backend/run.py, not `python app.py` directly — this module
# has a circular import with tasks.py (tasks.py does `from app import
# celery_app`) that only resolves correctly when `app` is imported under
# its real module name. Running this file as __main__ registers it in
# sys.modules as '__main__' instead of 'app', which breaks that import.