from typing import Optional

from flask import Request
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse


class TwilioService:
    def __init__(self, settings):
        self.settings = settings

    @staticmethod
    def normalize_phone(phone: str) -> str:
        phone = (phone or "").strip()
        if phone.startswith("whatsapp:"):
            phone = phone.replace("whatsapp:", "", 1)
        return phone

    @staticmethod
    def twiml(message: str) -> str:
        response = MessagingResponse()
        response.message(message)
        return str(response)

    def validate_request(self, request: Request) -> bool:
        if not self.settings.twilio_validate_requests:
            return True
        if not self.settings.twilio_auth_token:
            return False
        validator = RequestValidator(self.settings.twilio_auth_token)
        signature = request.headers.get("X-Twilio-Signature", "")
        return validator.validate(request.url, request.form, signature)

    @staticmethod
    def first_media(request: Request) -> tuple[Optional[str], Optional[str]]:
        try:
            count = int(request.form.get("NumMedia", "0"))
        except ValueError:
            count = 0
        if count < 1:
            return None, None
        return request.form.get("MediaUrl0"), request.form.get("MediaContentType0")
