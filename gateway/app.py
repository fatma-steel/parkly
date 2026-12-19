from contextlib import asynccontextmanager
import json
from pathlib import Path

import httpx
import jwt
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles

from py_common.config import settings
from py_common.errors import AppError
from py_common.errors import register_error_handlers
from py_common.logging import configure_logging, request_id, request_id_middleware

UPSTREAMS = {
    "auth": settings.auth_url,
    "parking": settings.parking_url,
    "charging": settings.charging_url,
    "billing": settings.billing_url,
    "notifications": settings.notification_url,
    "reports": settings.reporting_url,
    "media": settings.media_url,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(timeout=httpx.Timeout(15, connect=3))
    plan_file = Path(__file__).resolve().parents[1] / "frontend" / "parking-plan.json"
    if plan_file.exists():
        try:
            app.state.parking_plan = json.loads(plan_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            app.state.parking_plan = None
    else:
        app.state.parking_plan = None
    yield
    await app.state.http.aclose()


app = FastAPI(title="Parking + EV API Gateway", version="0.1.0", lifespan=lifespan)
configure_logging(settings.log_level)
app.middleware("http")(request_id_middleware)
register_error_handlers(app)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "api-gateway"}


@app.get("/api/parking-plan")
async def get_parking_plan(request: Request):
    return request.app.state.parking_plan or {"points": [], "slots": []}


@app.put("/api/parking-plan")
async def save_parking_plan(request: Request):
    plan = await request.json()
    request.app.state.parking_plan = plan
    plan_file = Path(__file__).resolve().parents[1] / "frontend" / "parking-plan.json"
    plan_file.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    return plan


@app.api_route("/api/v1/{service}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
@app.api_route("/api/v1/{service}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def proxy(service: str, request: Request, path: str = "") -> Response:
    upstream = UPSTREAMS.get(service)
    if upstream is None:
        raise HTTPException(status_code=404, detail="Unknown service")

    if service != "auth":
        authorization = request.headers.get("authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise HTTPException(status_code=401, detail="Bearer token required")
        try:
            jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        except jwt.InvalidTokenError as exc:
            raise HTTPException(status_code=401, detail="Invalid or expired token") from exc

    service_path = request.url.path
    if not service_path.startswith("/api/v1/"):
        service_path = f"/api/v1/{service}" + (f"/{path}" if path else "")
    target = f"{upstream}{service_path}"
    forwarded_headers = {
        key: value for key, value in request.headers.items() if key.lower() not in {"host", "content-length"}
    }
    # Middleware creates an id when the client did not send one; propagate it
    # to the upstream even when this optional FastAPI gateway is used directly.
    forwarded_headers.setdefault("x-request-id", request_id.get())
    try:
        result = await request.app.state.http.request(
            request.method,
            target,
            params=request.query_params,
            content=await request.body(),
            headers=forwarded_headers,
        )
    except httpx.RequestError as exc:
        raise AppError("UPSTREAM_UNAVAILABLE", "İlgili servis erişilemiyor", status_code=503) from exc
    response_headers = {
        key: value for key, value in result.headers.items()
        if key.lower() not in {"content-length", "transfer-encoding", "connection", "content-encoding"}
    }
    return Response(content=result.content, status_code=result.status_code, headers=response_headers)


@app.api_route("/api/{service}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
@app.api_route("/api/{service}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def legacy_proxy(service: str, request: Request, path: str = "") -> Response:
    if service == "v1":
        raise HTTPException(status_code=404, detail="Unknown service")
    return await proxy(service, request, path)


frontend_dir = Path(__file__).resolve().parents[1] / "frontend"
models_dir = Path(__file__).resolve().parents[1] / "models"
image_dir = Path(__file__).resolve().parents[1] / "image"
if models_dir.exists():
    app.mount("/models", StaticFiles(directory=models_dir), name="models")
if image_dir.exists():
    app.mount("/image", StaticFiles(directory=image_dir), name="image")
if (frontend_dir / "index.html").exists():
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
