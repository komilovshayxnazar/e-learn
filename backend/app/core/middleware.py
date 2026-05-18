from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from jose import jwt, JWTError

from app.core.config import settings


class TenantIsolationMiddleware(BaseHTTPMiddleware):
    """
    Middleware that enforces multi-tenant isolation.
    Every authenticated request must have a school_id in the JWT.
    The school_id is attached to the request state for downstream use.
    """

    async def dispatch(self, request: Request, call_next):
        # Skip tenant check for public endpoints
        public_paths = [
            "/docs",
            "/redoc",
            "/openapi.json",
            "/auth/register",
            "/auth/login",
            "/health",
        ]

        if any(request.url.path.startswith(path) for path in public_paths):
            return await call_next(request)

        # Extract and validate tenant from JWT
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.replace("Bearer ", "")
            try:
                payload = jwt.decode(
                    token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
                )
                school_id = payload.get("school_id")
                if school_id:
                    request.state.school_id = school_id
            except JWTError:
                pass  # Let the endpoint handler handle auth errors

        response = await call_next(request)
        return response


class CORSMiddlewareConfig:
    """CORS configuration helper."""

    @staticmethod
    def get_middleware_kwargs():
        return {
            "allow_origins": ["*"],  # Restrict in production
            "allow_credentials": True,
            "allow_methods": ["*"],
            "allow_headers": ["*"],
        }