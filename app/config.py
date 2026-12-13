import os


def database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "Переменная окружения DATABASE_URL не задана. "
            "Выполните: set -a; source .env; set +a"
        )
    return url
