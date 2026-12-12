"""Local-only configuration shared by the SQL Server helper scripts."""
import os
from pathlib import Path
import secrets
import sys

from dotenv import dotenv_values, set_key

ROOT = Path(__file__).resolve().parents[1]


def password(path, *, create=False):
    if path.is_symlink() or not path.is_file():
        raise SystemExit("Create a local .env from .env.example first.")
    path.chmod(0o600)
    configured = dotenv_values(path, interpolate=False)
    value = os.getenv("DB_PASSWORD") or configured.get("DB_PASSWORD")
    if not value and create:
        if "DB_PASSWORD" in os.environ:
            raise SystemExit("Unset the empty DB_PASSWORD override first.")
        value = "Aa9!" + secrets.token_hex(24)
        set_key(str(path), "DB_PASSWORD", value, quote_mode="never")
        path.chmod(0o600)
    if not value:
        raise SystemExit("Set DB_PASSWORD or start a fresh local container first.")
    return value


if __name__ == "__main__":
    if sys.stdout.isatty():
        raise SystemExit("Use the database helper scripts.")
    if sys.argv[1:] not in (["new"], ["existing"]):
        raise SystemExit("Expected new or existing.")
    sys.stdout.write(password(ROOT / ".env", create=sys.argv[1] == "new"))
