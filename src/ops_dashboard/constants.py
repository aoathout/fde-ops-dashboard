"""Shared literals. Values that appear more than once live here."""

SERVICE_NAME = "ops-dashboard"
APP_STAGE = "foundations"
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
# The plan requires a spend cap and does not name an amount. See docs/DECISIONS.md.
DEFAULT_DAILY_LLM_SPEND_CAP_USD = 2.0

RAW_LANDING_NOTE = "Raw landing file. Not normalized. Not a full historical extract."

SYNTHETIC_OPENED_AT = "2024-01-15T15:00:00Z"
SYNTHETIC_ROW_NOTE = "SYNTHETIC placeholder row. Not a Northgate work order."
WORK_ORDER_ID_PREFIX = "SYN"
MIN_STREET_NUMBER = 1
MAX_STREET_NUMBER = 200
COMPLAINT_TYPES = ("Street light out", "Pothole", "Missed collection")
STREET_NAMES = ("Synthetic Ave", "Fixture St", "Example Blvd")

HARNESS_NAME = "stub"
HARNESS_NOTE = (
    "Stub scorer over a synthetic fixture. It does not match 311 requests to work orders."
)
BASELINE_KEYS = ("case_count", "precision", "recall")

LOG_EXTRA_FIELDS = ("request_id", "app_env")
