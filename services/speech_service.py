import re
import tempfile
from time import monotonic
from typing import Optional
from urllib.parse import urlsplit

import requests

MAX_MEDIA_BYTES = 16 * 1024 * 1024


class SpeechService:
    def __init__(self, settings):
        self.settings = settings

    @staticmethod
    def is_audio(content_type: Optional[str]) -> bool:
        return bool(content_type and content_type.lower().startswith("audio/"))

    def transcribe_twilio_media(self, media_url: str, message_sid: str) -> str:
        if not self.settings.enable_voice:
            raise RuntimeError("Voice transcription is disabled.")
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required for voice transcription.")

        account_sid = self.settings.twilio_account_sid
        token = self.settings.twilio_auth_token
        url = urlsplit(media_url)
        path = (
            r"/2010-04-01/Accounts/(AC[0-9a-fA-F]{32})/"
            r"Messages/((?:SM|MM)[0-9a-fA-F]{32})/Media/ME[0-9a-fA-F]{32}"
        )
        match = re.fullmatch(path, url.path)
        if (
            url.scheme != "https" or url.netloc != "api.twilio.com"
            or url.query or url.fragment or not match or not token
            or match[1] != account_sid or match[2].lower() != message_sid.lower()
        ):
            raise ValueError("Invalid Twilio media resource.")

        with requests.Session() as session:
            # The CDN request must also be free of netrc credentials.
            session.trust_env = False
            with session.get(
                "https://api.twilio.com" + url.path, auth=(account_sid, token),
                stream=True, allow_redirects=False, timeout=(5, 15),
            ) as response:
                if response.is_redirect:
                    target = response.headers["Location"]
                    cdn = urlsplit(target)
                    if cdn.scheme != "https" or cdn.netloc != "mms.twiliocdn.com":
                        raise ValueError("Unexpected Twilio media redirect.")
                else:
                    return self._transcribe_download(response)
            with session.get(
                target, stream=True, allow_redirects=False, timeout=(5, 15)
            ) as response:
                return self._transcribe_download(response)

    def _transcribe_download(self, response) -> str:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError("Unexpected Twilio media response.")
        length = response.headers.get("content-length")
        if length is not None and int(length) > MAX_MEDIA_BYTES:
            raise ValueError("Twilio media exceeds the download limit.")
        suffix = self._suffix_from_content_type(response.headers.get("content-type"))
        deadline = monotonic() + 30
        with tempfile.TemporaryFile() as temp_file:
            size = 0
            for chunk in response.iter_content(chunk_size=64 * 1024):
                size += len(chunk)
                if size > MAX_MEDIA_BYTES or monotonic() > deadline:
                    raise ValueError("Twilio media exceeded download limits.")
                temp_file.write(chunk)
            temp_file.seek(0)
            from openai import OpenAI

            with OpenAI(api_key=self.settings.openai_api_key, timeout=30, max_retries=0) as client:
                transcription = client.audio.transcriptions.create(
                    model=self.settings.whisper_model, file=(f"voice{suffix}", temp_file),
                )
            return transcription.text.strip()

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
