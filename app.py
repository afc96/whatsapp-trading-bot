import logging
from urllib.parse import urlsplit

from config import settings
from flask import Flask, jsonify
from models.db import Database, DatabaseError
from routes.api import api_bp
from routes.webhook import webhook_bp
from services.bot_service import BotService
from services.nlp_service import NlpService
from services.response_service import ResponseService
from services.speech_service import SpeechService
from services.trading_service import TradingService
from services.twilio_service import TwilioService


def create_app(settings=settings):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = Flask(__name__)
    local = settings.environment == "development"
    if not local and (settings.enable_demo_api or settings.flask_debug):
        raise ValueError("Demo API and Flask debug mode require a local development launch.")
    if not local and not settings.twilio_validate_requests:
        raise ValueError("Public launches require Twilio signature verification.")
    if settings.twilio_validate_requests:
        url = urlsplit(settings.twilio_webhook_url)
        if (
            not settings.twilio_auth_token.strip()
            or url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.path != "/webhook"
            or url.query
            or url.fragment
        ):
            raise ValueError("Set a Twilio token and the public HTTPS /webhook URL.")

    db = Database(settings)
    trading = TradingService(db, settings)
    nlp = NlpService(settings=settings)
    responses = ResponseService()

    app.extensions["settings"] = settings
    app.extensions["db"] = db
    app.extensions["trading"] = trading
    app.extensions["nlp"] = nlp
    app.extensions["responses"] = responses
    app.extensions["bot"] = BotService(settings, nlp, trading, responses)
    app.extensions["twilio"] = TwilioService(settings)
    app.extensions["speech"] = SpeechService(settings)

    if settings.enable_demo_api:
        app.register_blueprint(api_bp, url_prefix="/api")
    elif settings.twilio_validate_requests:
        app.register_blueprint(webhook_bp)

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": settings.app_name}), 200

    @app.errorhandler(DatabaseError)
    def database_error(exc):
        logging.getLogger(__name__).error("Database request failed")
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
    app.run(host="127.0.0.1", port=settings.port, debug=settings.flask_debug)
