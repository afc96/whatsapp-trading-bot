import logging

from config import settings
from flask import Flask, jsonify
from flask_cors import CORS
from models.db import Database, DatabaseError
from routes.api import api_bp
from routes.webhook import webhook_bp
from services.bot_service import BotService
from services.nlp_service import NlpService
from services.response_service import ResponseService
from services.session_service import InMemorySessionStore
from services.speech_service import SpeechService
from services.trading_service import TradingService
from services.twilio_service import TwilioService


def create_app():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    db = Database(settings)
    trading = TradingService(db, settings)
    nlp = NlpService(settings=settings)
    responses = ResponseService()
    sessions = InMemorySessionStore(settings.session_ttl_seconds)

    app.extensions["settings"] = settings
    app.extensions["db"] = db
    app.extensions["trading"] = trading
    app.extensions["nlp"] = nlp
    app.extensions["responses"] = responses
    app.extensions["sessions"] = sessions
    app.extensions["bot"] = BotService(settings, nlp, trading, responses, sessions)
    app.extensions["twilio"] = TwilioService(settings)
    app.extensions["speech"] = SpeechService(settings)

    app.register_blueprint(webhook_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": settings.app_name}), 200

    @app.errorhandler(DatabaseError)
    def database_error(exc):
        logging.getLogger(__name__).exception("Database request failed")
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "database_unavailable",
                    "message": (
                        "The database request could not be completed. "
                        "Check MSSQL connectivity and try again."
                    ),
                }
            ),
            503,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=settings.port, debug=settings.flask_debug)
