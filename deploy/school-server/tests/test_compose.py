"""Lightweight checks for the school-server Compose package (#212).

Runs `docker compose config` to validate the file and asserts the profile/auth
wiring. Skips when the Docker Compose plugin is not available (CI without
Docker), so it never blocks unrelated jobs.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
COMPOSE = HERE / "docker-compose.school.yml"

TEMP_ENV = """\
POSTGRES_USER=counselorbot
POSTGRES_PASSWORD=test-password
POSTGRES_DB=counselorbot
COUNSELORBOT_FRONTEND_SECRET=test-frontend-secret
COUNSELORBOT_PUBLIC_ORIGIN=http://127.0.0.1:18780
SCHOOL_DOMAIN=localhost
SCHOOL_SITE_ADDRESS=:18780
CADDY_AUTO_HTTPS_DIRECTIVE=auto_https off
CADDY_HTTP_PORT=18780
CADDY_HTTPS_PORT=18743
CADDY_BIND=127.0.0.1
BACKUP_KEEP=14
"""


def _has_compose() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        subprocess.run(
            ["docker", "compose", "version"], check=True,
            capture_output=True, text=True,
        )
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


@unittest.skipUnless(_has_compose(), "docker compose non disponibile")
class ComposeConfigTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.env_file = Path(self._tmp.name) / "env"
        self.env_file.write_text(TEMP_ENV)

    def tearDown(self):
        self._tmp.cleanup()

    def _config(self) -> str:
        env = dict(os.environ, SCHOOL_ENV_FILE=str(self.env_file))
        result = subprocess.run(
            ["docker", "compose", "--env-file", str(self.env_file),
             "-f", str(COMPOSE), "config"],
            check=True, capture_output=True, text=True, env=env,
        )
        return result.stdout

    def test_renders_school_profile_and_auth(self):
        rendered = self._config()
        self.assertIn("COUNSELORBOT_PROFILE: school-server", rendered)
        self.assertIn("AUTH_PROVIDER: institute", rendered)
        self.assertIn("COUNSELORBOT_AUTH_PROVIDER: institute", rendered)
        self.assertIn("caddy", rendered)
        self.assertIn("reverse_proxy", (HERE / "Caddyfile").read_text())
        self.assertIn("PRIVACY_LOCAL_HOSTS: host.docker.internal", rendered)
        self.assertIn("host.docker.internal=host-gateway", rendered)

    def test_school_scripts_are_executable(self):
        for name in ("install.sh", "backup.sh", "restore.sh", "update.sh"):
            self.assertTrue(os.access(HERE / name, os.X_OK), name)


if __name__ == "__main__":
    unittest.main()
