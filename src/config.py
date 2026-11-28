"""Project paths and settings shared by every pipeline step."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"

YEAR = 2026
QUARTERS = (1, 2, 3, 4)

# SEC fair-access limit is 10 requests/second; stay comfortably below it.
MAX_REQUESTS_PER_SECOND = 8.0



def load_dotenv(path: Path = PROJECT_ROOT / ".env") -> None:
    """Load KEY=VALUE lines from a .env file into os.environ.

    Variables already set in the environment take precedence.
    """
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def get_user_agent() -> str:
    """Return the SEC User-Agent string, e.g. "Jane Doe jane@example.org".

    Raises:
        RuntimeError: if SEC_USER_AGENT is missing or still the placeholder.
    """
    load_dotenv()
    user_agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if not user_agent or "@" not in user_agent or "example.com" in user_agent:
        raise RuntimeError(
            "SEC_USER_AGENT is missing or invalid. Copy .env.example to .env and set it to " 
            " Full name email@domain"
        )
    return user_agent