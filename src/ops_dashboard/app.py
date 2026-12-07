import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from ops_dashboard import __version__
from ops_dashboard.config import Settings
from ops_dashboard.constants import (
    HEALTH_PATH,
    HEALTH_STATUS_OK,
    REQUEST_ID_HEADER,
    SERVICE_NAME,
)
from ops_dashboard.web import register_routes


class HealthBody(BaseModel):
    status: str
    service: str


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="Northgate ops dashboard", version=__version__)
    app.state.settings = settings or Settings()
    app.add_middleware(RequestIdMiddleware)
    register_routes(app)

    @app.get(HEALTH_PATH)
    def health() -> HealthBody:
        return HealthBody(status=HEALTH_STATUS_OK, service=SERVICE_NAME)

    return app


app = create_app()
