"""Shared literals. Values that appear more than once live here."""

SERVICE_NAME = "ops-dashboard"
APP_STAGE = "mvp"
HEALTH_PATH = "/health"
HEALTH_STATUS_OK = "ok"
ROOT_PATH = "/"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_LOG_LEVEL = "info"
DEFAULT_APP_ENV = "development"
ALLOWED_LOG_LEVELS = ("debug", "info", "warning", "error")

DEFAULT_USER_AGENT = "fde-ops-dashboard (https://github.com/aoathout/fde-ops-dashboard)"
HTTP_ACCEPT = "application/json"
HTTP_TIMEOUT_SECONDS = 30.0
SOCRATA_APP_TOKEN_HEADER = "X-App-Token"
USER_AGENT_HEADER = "User-Agent"
ACCEPT_HEADER = "Accept"
REQUEST_ID_HEADER = "x-request-id"

NYC_OPEN_DATA_RESOURCE = "https://data.cityofnewyork.us/resource"
SOCRATA_311_RESOURCE_ID = "erm2-nwe9"
SOCRATA_COLLISIONS_RESOURCE_ID = "h9gi-nx95"
NWS_ALERTS_URL = "https://api.weather.gov/alerts/active?area=NY"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
CITIBIKE_GBFS_URL = "https://gbfs.citibikenyc.com/gbfs/gbfs.json"

# Placeholder point for a sample forecast. The plan does not define a district boundary.
SAMPLE_LATITUDE = 40.71
SAMPLE_LONGITUDE = -74.01
OPEN_METEO_CURRENT = "temperature_2m,precipitation"
OPEN_METEO_TIMEZONE = "UTC"

DEFAULT_FETCH_LIMIT = 100
MIN_FETCH_LIMIT = 1
MAX_FETCH_LIMIT = 5000
DEFAULT_DATA_RAW_DIR = "data/raw"

FIXTURE_PROVIDER = "fixture"
DEFAULT_LLM_MODEL = "fixture-replay"
DEFAULT_LLM_FIXTURE_DIR = "evals/fixtures/llm"
# Cross-repo default. Demo deploys set DAILY_SPEND_CAP_USD explicitly. See docs/DECISIONS.md.
DEFAULT_DAILY_SPEND_CAP_USD = 0.0

SOURCE_TIMEZONE = "America/New_York"
REPLAY_AS_OF = "2024-01-16T16:00:00-05:00"
REPLAY_WINDOW_START = "2024-01-15T00:00:00-05:00"
NORTHGATE_BOARDS = ("01 MANHATTAN", "02 MANHATTAN", "03 MANHATTAN")
SNAPSHOT_DIR = "data/snapshots"
CUSTOMER_DIR = "data/customer"
MART_DIR = "data/mart"

MATCH_THRESHOLD = 0.7
REFERENCE_SCORE = 1.0
TYPE_CONFLICT_SCORE = 0.55
ADDRESS_SCORE = 0.86
FUZZY_SCORE = 0.74
FUZZY_MIN_RATIO = 0.9
TIME_WINDOW_HOURS = 36
WORK_ORDER_OPEN_LAG_MINUTES = 10

BREACH_LEAD_HOURS = 8.0
BREACH_MIN_AGE_FRACTION = 0.25
SPIKE_WINDOW_HOURS = 6
SPIKE_MIN_COUNT = 3
SPIKE_RATIO = 2.0
STALE_AFTER_HOURS = 24.0
BROKEN_FEED_AGE_HOURS = 48.0
DEFAULT_TARGET_HOURS = 48

AGE_BUCKETS = (
    (0.0, 12.0, "0-12h"),
    (12.0, 24.0, "12-24h"),
    (24.0, 72.0, "24-72h"),
    (72.0, None, "72h+"),
)

FETCH_ATTEMPTS = 3
FETCH_BACKOFF_SECONDS = 0.4

STREET_SUFFIXES = {
    "STREET": "ST",
    "AVENUE": "AVE",
    "BOULEVARD": "BLVD",
    "PLACE": "PL",
    "ROAD": "RD",
}
STREET_DIRECTIONS = {"EAST": "E", "WEST": "W", "NORTH": "N", "SOUTH": "S"}
STRATEGY_MODULUS = 7
RENAME_COLUMN_AFTER_INDEX = 12
NO_WORK_ORDER_STRATEGY = 0
ADDRESS_STRATEGY = 1
FUZZY_STRATEGY = 4
TYPE_CONFLICT_STRATEGY = 5

RAW_LANDING_NOTE = "Raw landing file. Not normalized. Not a full historical extract."

SYNTHETIC_OPENED_AT = "2024-01-15T15:00:00Z"
SYNTHETIC_ROW_NOTE = "SYNTHETIC placeholder row. Not a Northgate work order."
WORK_ORDER_ID_PREFIX = "SYN"
MIN_STREET_NUMBER = 1
MAX_STREET_NUMBER = 200
COMPLAINT_TYPES = ("Street light out", "Pothole", "Missed collection")
STREET_NAMES = ("Synthetic Ave", "Fixture St", "Example Blvd")

HARNESS_NAME = "reconciliation"
HARNESS_NOTE = (
    "Scored against the generator's known work-order links for the committed 311 snapshot. "
    "A link whose work order opens after the replay instant is not yet expected. "
    "Type conflicts are left unmatched, so recall is not 100%."
)
BASELINE_KEYS = ("case_count", "precision", "recall")

LOG_EXTRA_FIELDS = ("request_id", "app_env")
