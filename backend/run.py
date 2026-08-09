"""
Dev server entrypoint. Must import `app` under its real module name (not
run app.py as __main__) so tasks.py's `from app import celery_app` resolves
against the same in-progress module instead of triggering a second import.
Flask-SocketIO also requires socketio.run() (not `flask run`) to actually
deliver WebSocket broadcasts to connected clients.
"""
from app import app, socketio

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
