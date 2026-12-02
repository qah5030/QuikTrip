"""Read server settings without exposing or modifying the local .env file."""
import os
from pathlib import Path


def setting(name, default=''):
    value = os.environ.get(name, '').strip()
    if value:
        return value
    path = Path(__file__).resolve().parents[1] / '.env'
    if path.exists():
        for line in path.read_text().splitlines():
            key, sep, value = line.strip().partition('=')
            if sep and key.strip() == name:
                return value.strip().strip('\"\'')
    return default
