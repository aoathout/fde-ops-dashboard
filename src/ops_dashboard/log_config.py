import json
import logging
import sys

from ops_dashboard.constants import LOG_EXTRA_FIELDS


class JsonFormatter(logging.Formatter):
    """One JSON object per log line, with a small allow-list of extra fields."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in LOG_EXTRA_FIELDS:
            if field in record.__dict__:
                payload[field] = record.__dict__[field]
        return json.dumps(payload, sort_keys=True)


def configure_logging(level: str) -> None:
    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    root.setLevel(level.upper())
