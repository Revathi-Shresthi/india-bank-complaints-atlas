"""Connect to the project's PostgreSQL database.

Connection details come from the .env file in the project folder (the same
file docker-compose.yml reads), so the password is never written in code.
"""
from pathlib import Path

import psycopg

ENV_FILE = Path(".env")


def read_env(path=ENV_FILE):
    """Read KEY=value lines from .env into a dict (comments and blank lines skipped)."""
    if not path.exists():
        raise FileNotFoundError(".env not found: copy .env.example to .env and set a password")
    settings = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            settings[key.strip()] = value.strip()
    return settings


def connect():
    s = read_env()
    return psycopg.connect(
        host=s["POSTGRES_HOST"], port=s["POSTGRES_PORT"], dbname=s["POSTGRES_DB"],
        user=s["POSTGRES_USER"], password=s["POSTGRES_PASSWORD"], connect_timeout=5,
    )
