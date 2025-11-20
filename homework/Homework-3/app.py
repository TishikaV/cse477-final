from flask_app import create_app, socketio
import os

app = create_app(debug=True)

if __name__ == "__main__":
    # allow_unsafe_werkzeug avoids the RuntimeError you saw
    socketio.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
        allow_unsafe_werkzeug=True
    )
