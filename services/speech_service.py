import os
import tempfile
from typing import Optional

import requests


class SpeechService:
    def __init__(self, settings):
        self.settings = settings

    @staticmethod
    def is_audio(content_type: Optional[str]) -> bool:
        return bool(content_type and content_type.lower().startswith("audio/"))

    def transcribe_twilio_media(self, media_url: str) -> str:
        if not self.settings.enable_voice:
            raise RuntimeError("Voice transcription is disabled.")
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required for voice transcription.")

        auth = None
        if self.settings.twilio_account_sid and self.settings.twilio_auth_token:
            auth = (self.settings.twilio_account_sid, self.settings.twilio_auth_token)

        media_response = requests.get(media_url, auth=auth, timeout=30)
        media_response.raise_for_status()

        suffix = self._suffix_from_content_type(
            media_response.headers.get("content-type")
        )
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(media_response.content)
            temp_path = temp_file.name

        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.settings.openai_api_key)
            with open(temp_path, "rb") as audio_file:
                transcription = client.audio.transcriptions.create(
                    model=self.settings.whisper_model,
                    file=audio_file,
                )
            return transcription.text.strip()
        finally:
            try:
                os.remove(temp_path)
            except OSError:
                pass

    @staticmethod
    def _suffix_from_content_type(content_type: Optional[str]) -> str:
        if not content_type:
            return ".ogg"
        content_type = content_type.lower()
        if "mpeg" in content_type or "mp3" in content_type:
            return ".mp3"
        if "wav" in content_type:
            return ".wav"
        if "mp4" in content_type or "m4a" in content_type:
            return ".m4a"
        return ".ogg"
