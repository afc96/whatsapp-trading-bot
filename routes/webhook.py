import logging

from flask import Blueprint, Response, current_app, request

webhook_bp = Blueprint("webhook", __name__)
logger = logging.getLogger(__name__)


@webhook_bp.route("/webhook", methods=["POST"])
def whatsapp_webhook():
    twilio = current_app.extensions["twilio"]
    bot = current_app.extensions["bot"]
    speech = current_app.extensions["speech"]

    if not twilio.validate_request(request):
        return Response("Invalid Twilio signature", status=403)

    from_number = twilio.normalize_phone(request.form.get("From", ""))
    body = (request.form.get("Body") or "").strip()
    message_sid = request.form.get("MessageSid")
    media_url, media_content_type = twilio.first_media(request)

    source = "text"
    text = body

    if media_url and speech.is_audio(media_content_type):
        try:
            text = speech.transcribe_twilio_media(media_url)
            source = "voice"
        except Exception as exc:
            logger.exception("Voice transcription failed")
            # Keep voice failures recoverable during the demo: text messages should
            # continue to work even when the speech provider or media download fails.
            message = (
                "I received your voice note, but I could not transcribe it. "
                "Please type the command or try the voice note again."
            )
            return Response(twilio.twiml(message), mimetype="application/xml")

    if not text:
        text = "help"

    reply = bot.handle_text(from_number, text, message_sid=message_sid, source=source)
    return Response(twilio.twiml(reply), mimetype="application/xml")
