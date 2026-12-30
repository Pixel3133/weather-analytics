import os

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

SQLALCHEMY_DATABASE_URI = os.environ["SUPERSET_DATABASE_URI"]

WTF_CSRF_ENABLED = True

ENABLE_PROXY_FIX = False

ROW_LIMIT = 5000

SQLLAB_TIMEOUT = 300

WEBSERVER_TIMEOUT = 60

# Cache chart query results only. Dashboard metadata stays in PostgreSQL.
DATA_CACHE_CONFIG = {
    "CACHE_TYPE": "RedisCache",
    "CACHE_REDIS_HOST": os.getenv("SUPERSET_REDIS_HOST", "redis"),
    "CACHE_REDIS_PORT": int(os.getenv("SUPERSET_REDIS_PORT", "6379")),
    "CACHE_KEY_PREFIX": "weather:charts:",
    "CACHE_DEFAULT_TIMEOUT": int(os.getenv("SUPERSET_CACHE_TTL", "60")),
}
