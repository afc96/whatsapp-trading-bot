import os
from pathlib import Path
import shutil
import subprocess

import pytest
from scripts.local_db import password

ROOT = Path(__file__).resolve().parents[1]


def test_secret_is_unique_private_and_stable(tmp_path, monkeypatch):
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    paths = [tmp_path / name for name in ("first", "second")]
    for path in paths:
        shutil.copyfile(ROOT / ".env.example", path)
        with pytest.raises(SystemExit):
            password(path)
    first = password(paths[0], create=True)
    assert len(first) >= 32
    assert first == password(paths[0], create=True)
    assert first != password(paths[1], create=True)
    assert paths[0].stat().st_mode & 0o777 == 0o600


def test_no_implicit_reset():
    result = subprocess.run(["sh", str(ROOT / "scripts/init_local_db.sh")], capture_output=True)
    assert result.returncode == 2


def test_helper_uses_loopback_and_hides_password(tmp_path):
    scripts = tmp_path / "scripts"
    shutil.copytree(ROOT / "scripts", scripts)
    shutil.copyfile(ROOT / ".env.example", tmp_path / ".env")
    docker = tmp_path / "docker"
    docker.write_text("""#!/bin/sh
printf '%s\\n' "$*" >> docker.args
case "$1" in
  container) exit 1 ;;
  run) test -n "$MSSQL_SA_PASSWORD" ;;
  exec) test -n "$SQLCMDPASSWORD" ;;
esac
""")
    docker.chmod(0o700)
    env = dict(os.environ, PATH=str(tmp_path) + os.pathsep + os.environ["PATH"])
    env.pop("DB_PASSWORD", None)
    result = subprocess.run(["sh", "scripts/start_local_mssql.sh"], env=env, cwd=tmp_path,
                            text=True, capture_output=True, check=True, timeout=10)
    args = (tmp_path / "docker.args").read_text()
    assert "127.0.0.1:1433:1433" in args
    secret = next(line.split("=", 1)[1] for line in (tmp_path / ".env").read_text().splitlines()
                  if line.startswith("DB_PASSWORD="))
    assert secret and secret not in result.stdout + result.stderr + args
