import os
import shutil
import subprocess
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from dotenv import dotenv_values

import create_superuser


@pytest.mark.skipif(os.name != "posix", reason="The Docker test double uses a POSIX shell")
@pytest.mark.parametrize("installer", ["setup.sh", "setup.ps1"])
def test_setup_preserves_credentials_and_waits_for_services(tmp_path, installer):
    windows = installer == "setup.ps1"
    if windows and not shutil.which("pwsh"):
        pytest.skip("PowerShell is not installed")
    tmp_path = tmp_path / "ticket project"
    tmp_path.mkdir()
    root = Path(__file__).resolve().parents[1]
    for name in (installer, ".env.example"):
        shutil.copy(root / name, tmp_path)
    docker = tmp_path / "docker"
    docker.write_text(
        '#!/bin/sh\necho "$*" >> calls\n'
        'if [ "$1" = info ]; then echo linux; fi\n'
        'if [ "$2" = up ] && [ -f fail ]; then exit 1; fi\n'
    )
    docker.chmod(0o700)
    env = dict(os.environ, PATH=f"{tmp_path}:{os.environ['PATH']}")
    command = ["pwsh", "-NoProfile", "-File"] if windows else ["sh"]
    command.append(str(tmp_path / installer))
    first = subprocess.run(command, env=env, capture_output=True, text=True, check=True)
    config = tmp_path / ".env"
    settings = dotenv_values(config)
    assert config.stat().st_mode & 0o777 == 0o600
    assert settings["TICKET_BIND_IP"] == "127.0.0.1"
    assert len(settings["SECRET_KEY"]) == 96
    assert len(settings["TICKET_DB_PASSWORD"]) == 48
    assert settings["TICKET_DB_PASSWORD"] in settings["DATABASE_URL"]
    assert settings["SECRET_KEY"] not in first.stdout + first.stderr
    assert settings["TICKET_DB_PASSWORD"] not in first.stdout + first.stderr
    calls = tmp_path / "calls"
    assert calls.read_text().splitlines()[-2:] == [
        "compose up --build -d --wait --wait-timeout 180",
        "compose exec app python -m create_superuser --if-needed",
    ]
    original = config.read_bytes()
    (tmp_path / "fail").touch()
    retry = command + (["-NoBuild"] if windows else ["--no-build"])
    again = subprocess.run(retry, env=env, capture_output=True)
    assert again.returncode != 0
    assert config.read_bytes() == original
    assert calls.read_text().splitlines()[-1].startswith("compose up --no-build")
    (tmp_path / "fail").unlink()
    subprocess.run(retry, env=env, capture_output=True, check=True)
    assert config.read_bytes() == original
    assert calls.read_text().splitlines()[-1] == "compose exec app python -m create_superuser --if-needed"
    assert not list(tmp_path.glob(".env.setup.*"))


@pytest.mark.parametrize("checks, expected", [([True], 0), ([False, True], 1)])
def test_setup_never_prompts_or_promotes_existing_staff(checks, expected):
    with (
        patch("sys.argv", ["create_superuser", "--if-needed"]),
        patch.object(create_superuser.UserRepository, "has_admin", AsyncMock(side_effect=checks)),
        patch("builtins.input", side_effect=AssertionError("unexpected prompt")),
        patch.object(create_superuser, "promote_admin") as promote,
    ):
        assert create_superuser.main() == expected
        promote.assert_not_called()
