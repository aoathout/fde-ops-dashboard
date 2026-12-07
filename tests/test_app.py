from fastapi.testclient import TestClient

from ops_dashboard.app import create_app
from ops_dashboard.config import Settings
from ops_dashboard.constants import (
    HEALTH_PATH,
    HEALTH_STATUS_OK,
    REQUEST_ID_HEADER,
    SERVICE_NAME,
)


def test_health() -> None:
    app = create_app(Settings(_env_file=None))
    with TestClient(app) as client:
        health = client.get(HEALTH_PATH)
        supplied = client.get(HEALTH_PATH, headers={REQUEST_ID_HEADER: "req-test"})

    assert health.status_code == 200
    assert health.json() == {"status": HEALTH_STATUS_OK, "service": SERVICE_NAME}
    assert health.headers[REQUEST_ID_HEADER]
    assert supplied.headers[REQUEST_ID_HEADER] == "req-test"
