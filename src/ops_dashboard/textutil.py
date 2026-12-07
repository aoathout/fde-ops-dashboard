"""Address canonicalization and the messy date formats in the work-order export."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from ops_dashboard.constants import SOURCE_TIMEZONE, STREET_DIRECTIONS, STREET_SUFFIXES

EASTERN = ZoneInfo(SOURCE_TIMEZONE)

NOTE_LABELED_UTC = "labeled_utc"
NOTE_US_FORMAT = "us_format_assumed_eastern"
NOTE_OFFSET = "offset"
NOTE_NAIVE_EASTERN = "naive_assumed_eastern"
NOTE_RENAMED_COLUMN = "renamed_column"
NOTE_DUPLICATE_ID = "duplicate_id"
NOTE_CLOSED_BEFORE_OPENED = "closed_before_opened"


def canonicalize_address(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in value.upper())
    tokens: list[str] = []
    for token in cleaned.split():
        directed = STREET_DIRECTIONS.get(token, token)
        tokens.append(STREET_SUFFIXES.get(directed, directed))
    return " ".join(tokens)


def typo_address(canonical: str) -> str:
    """Drop one character from the longest word so fuzzy matching has work to do."""
    tokens = canonical.split()
    if not tokens:
        return canonical
    index = max(range(len(tokens)), key=lambda item: len(tokens[item]))
    word = tokens[index]
    if len(word) < 5:
        return canonical
    tokens[index] = word[0] + word[2:]
    return " ".join(tokens)


def parse_flexible_time(value: str) -> tuple[datetime, str]:
    text = value.strip()
    if text.endswith("Z"):
        parsed = datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        return parsed, NOTE_LABELED_UTC
    if "/" in text:
        parsed = datetime.strptime(text, "%m/%d/%Y %I:%M %p").replace(tzinfo=EASTERN)
        return parsed, NOTE_US_FORMAT
    if "T" in text:
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=EASTERN)
        return parsed, NOTE_OFFSET
    parsed = datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=EASTERN)
    return parsed, NOTE_NAIVE_EASTERN


def parse_311_timestamp(value: str | None) -> datetime | None:
    """311 stores America/New_York wall time with no offset."""
    if value is None or not str(value).strip():
        return None
    text = str(value).strip()
    naive = datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S")
    return naive.replace(tzinfo=EASTERN)


def format_opened(instant: datetime, style: str) -> str:
    local = instant.astimezone(EASTERN)
    if style == "offset":
        return local.isoformat(timespec="minutes")
    if style == "us":
        return local.strftime("%m/%d/%Y %I:%M %p")
    if style == "naive":
        return local.strftime("%Y-%m-%d %H:%M")
    if style == "zulu_mislabeled":
        return local.strftime("%Y-%m-%dT%H:%M:%SZ")
    raise ValueError(f"unknown date style {style}")


def hours_between(start: datetime, end: datetime) -> float:
    return (end - start).total_seconds() / 3600
