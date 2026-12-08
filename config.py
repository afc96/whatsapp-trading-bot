import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "ZMX C-Trade WhatsApp NLP Bot")
    environment: str = os.getenv("APP_ENV", "development")
    port: int = int(os.getenv("PORT", "5050"))
    flask_debug: bool = _bool("FLASK_DEBUG", False)
    enable_demo_api: bool = _bool("ENABLE_DEMO_API", False)

    db_driver: str = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    db_server: str = os.getenv("DB_SERVER", "localhost")
    db_database: str = os.getenv("DB_DATABASE", "Chatbot")
    db_username: str = os.getenv("DB_USERNAME", "")
    db_password: str = os.getenv("DB_PASSWORD", "")
    db_trusted_connection: bool = _bool("DB_TRUSTED_CONNECTION", False)
    db_encrypt: str = os.getenv("DB_ENCRYPT", "no")
    db_trust_server_certificate: str = os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes")
    db_timeout_seconds: int = int(os.getenv("DB_TIMEOUT_SECONDS", "8"))

    twilio_account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "")
    twilio_validate_requests: bool = _bool("TWILIO_VALIDATE_REQUESTS", False)
    twilio_webhook_url: str = os.getenv("TWILIO_WEBHOOK_URL", "")

    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    whisper_model: str = os.getenv("WHISPER_MODEL", "whisper-1")
    enable_llm_fallback: bool = _bool("ENABLE_LLM_FALLBACK", False)
    enable_voice: bool = _bool("ENABLE_VOICE", True)

    require_trade_confirmation: bool = _bool("REQUIRE_TRADE_CONFIRMATION", True)
    auto_create_demo_users: bool = _bool("AUTO_CREATE_DEMO_USERS", True)
    default_demo_cash_balance: float = float(
        os.getenv("DEFAULT_DEMO_CASH_BALANCE", "1000")
    )
    session_ttl_seconds: int = int(os.getenv("SESSION_TTL_SECONDS", "600"))

    def odbc_connection_string(self) -> str:
        parts = [
            f"DRIVER={{{self.db_driver}}}",
            f"SERVER={self.db_server}",
            f"DATABASE={self.db_database}",
            f"Encrypt={self.db_encrypt}",
            f"TrustServerCertificate={self.db_trust_server_certificate}",
            f"Connection Timeout={self.db_timeout_seconds}",
        ]
        if self.db_trusted_connection:
            parts.append("Trusted_Connection=yes")
        else:
            parts.extend([f"UID={self.db_username}", f"PWD={self.db_password}"])
        return ";".join(parts)


settings = Settings()
