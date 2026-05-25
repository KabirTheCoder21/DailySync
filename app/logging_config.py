import logging.config

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,

    "formatters": {
        "default": {
            "format": "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        },
    },

    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
        },
    },

    "loggers": {
        "": {
            "handlers": ["console"],
            "level": "DEBUG",
        },

        # 🔇 THIRD-PARTY NOISE
        "python_multipart": {
            "level": "INFO",
        },
        "python_multipart.multipart": {
            "level": "INFO",
        },

        # (optional but recommended)
        "uvicorn": {"level": "DEBUG"},
        "sqlalchemy.engine": {"level": "WARNING"},
    },
}

def setup_logging():
    logging.config.dictConfig(LOGGING_CONFIG)
