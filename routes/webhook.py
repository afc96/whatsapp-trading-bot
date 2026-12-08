import logging
import re

from flask import Blueprint, Response, current_app, request
from services.bot_service import ReceiptOwnerMismatch

webhook_bp = Blueprint("webhook", __name__)
logger = logging.getLogger(__name__)


@webhook_bp.route("/webhook", methods=["POST"])
def whatsapp_webhook():
    twilio = current_app.extensions["twilio"]
    bot = current_app.extensions["bot"]
    speech = current_app.extensions["speech"]

    if not twilio.validate_request(request):
        return Response("Invalid Twilio signature", status=403)

    sender = request.form.get("From", "")
    body = (request.form.get("Body") or "").strip()
    message_sid = request.form.get("MessageSid", "")
    if not re.fullmatch(r"whatsapp:\+[1-9][0-9]{1,14}", sender):
        return Response("Invalid WhatsApp sender", status=400)
    if not re.fullmatch(r"(?:SM|MM)[0-9a-fA-F]{32}", message_sid):
        return Response("Invalid MessageSid", status=400)
    from_number = twilio.normalize_phone(sender)

    try:
        reply = bot.get_processed_response(from_number, message_sid)
        if reply is None:
            reply = process_new_message(bot, speech, twilio, from_number, message_sid, body)
    except ReceiptOwnerMismatch:
        return Response("Invalid MessageSid", status=400)
    return Response(twilio.twiml(reply), mimetype="application/xml")


def process_new_message(bot, speech, twilio, phone, message_sid, body):
    media_url, media_content_type = twilio.first_media(request)
    if not media_url or not speech.is_audio(media_content_type):
        return bot.handle_text(phone, body or "help", message_sid=message_sid)

    try:
        text = speech.transcribe_twilio_media(media_url, message_sid)
    except Exception:
        logger.warning("Voice transcription failed")
        return bot.handle_text(
            phone, "", message_sid=message_sid,
            fallback_reply=(
                "I received your voice note, but I could not transcribe it. "
                "Please type the command or try the voice note again."
            ),
        )
    return bot.handle_text(phone, text or "help", message_sid=message_sid, source="voice")
