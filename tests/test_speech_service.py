from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from services import speech_service

ACCOUNT = "AC" + "1" * 32
MESSAGE = "SM" + "2" * 32
MEDIA = "ME" + "3" * 32
URL = f"https://api.twilio.com/2010-04-01/Accounts/{ACCOUNT}/Messages/{MESSAGE}/Media/{MEDIA}"


@pytest.fixture
def download(monkeypatch):
    session = MagicMock()
    openai = MagicMock()
    client = openai.__enter__.return_value

    def transcribe(*, model, file):
        assert model == "test"
        name, audio = file
        assert name == "voice.ogg"
        assert audio.read() == b"abc"
        return SimpleNamespace(text="  example  ")

    client.audio.transcriptions.create.side_effect = transcribe
    monkeypatch.setattr(speech_service.requests, "Session", lambda: session)
    monkeypatch.setattr("openai.OpenAI", lambda **_: openai)
    settings = SimpleNamespace(
        enable_voice=True, openai_api_key="test", twilio_account_sid=ACCOUNT,
        twilio_auth_token="test", whisper_model="test",
    )
    return speech_service.SpeechService(settings), session.__enter__.return_value, client


def response(*, status=200, headers=None, chunks=()):
    result = MagicMock(status_code=status, headers=headers or {})
    result.__enter__.return_value = result
    result.is_redirect = status == 307
    result.iter_content.return_value = iter(chunks)
    return result


@pytest.mark.parametrize("url", [
    URL.replace("api.twilio.com", "api.twilio.com.example"),
    URL.replace(ACCOUNT, "AC" + "0" * 32),
    URL.replace(MESSAGE, "SM" + "0" * 32),
])
def test_rejected_initial_destination_has_no_network_call(download, url):
    service, session, _ = download
    with pytest.raises(ValueError):
        service.transcribe_twilio_media(url, MESSAGE)
    session.get.assert_not_called()


def test_redirect_credentials_are_scoped_to_the_api(download):
    service, session, _ = download
    cdn = "https://mms.twiliocdn.com/example?signature=test"
    session.get.side_effect = [
        response(status=307, headers={"Location": cdn}),
        response(chunks=[b"abc"]),
    ]
    assert service.transcribe_twilio_media(URL, MESSAGE) == "example"
    initial, redirect = session.get.call_args_list
    assert initial.kwargs["auth"] == (ACCOUNT, "test")
    assert redirect.args == (cdn,)
    assert not redirect.kwargs.get("auth")
    assert all(not call.kwargs["allow_redirects"] for call in (initial, redirect))


def test_untrusted_redirect_is_not_fetched(download):
    service, session, _ = download
    session.get.return_value = response(status=307, headers={"Location": "https://example.test"})
    with pytest.raises(ValueError):
        service.transcribe_twilio_media(URL, MESSAGE)
    assert session.get.call_count == 1


def test_stream_limit_without_content_length(download, monkeypatch):
    service, session, client = download
    monkeypatch.setattr(speech_service, "MAX_MEDIA_BYTES", 4)
    media = response(chunks=[b"abc", b"def"])
    session.get.return_value = media
    with pytest.raises(ValueError):
        service.transcribe_twilio_media(URL, MESSAGE)
    media.__exit__.assert_called_once()
    client.audio.transcriptions.create.assert_not_called()
