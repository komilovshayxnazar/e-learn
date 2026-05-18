"""
Basic tests for the Hayotiy Ilm API.
Tests are designed to run against a test database or with mocked dependencies.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_health_check(client):
    """Test that the health check endpoint returns healthy status."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "Hayotiy Ilm" in data["app"]


@pytest.mark.asyncio
async def test_swagger_docs(client):
    """Test that Swagger docs are accessible."""
    response = await client.get("/docs")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_openapi_schema(client):
    """Test that OpenAPI schema is generated correctly."""
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "Hayotiy Ilm API"


@pytest.mark.asyncio
async def test_register_endpoint_exists(client):
    """Test that the register endpoint is defined."""
    response = await client.get("/openapi.json")
    schema = response.json()
    paths = schema["paths"]
    assert "/auth/register" in paths
    assert paths["/auth/register"]["post"] is not None


@pytest.mark.asyncio
async def test_login_endpoint_exists(client):
    """Test that the login endpoint is defined."""
    response = await client.get("/openapi.json")
    schema = response.json()
    paths = schema["paths"]
    assert "/auth/login" in paths
    assert paths["/auth/login"]["post"] is not None


@pytest.mark.asyncio
async def test_quizzes_endpoint_exists(client):
    """Test that quizzes endpoints are defined."""
    response = await client.get("/openapi.json")
    schema = response.json()
    paths = schema["paths"]
    assert "/quizzes/" in paths
    assert "/quizzes/{quiz_id}" in paths
    assert "/quizzes/{quiz_id}/attempt" in paths


@pytest.mark.asyncio
async def test_schools_endpoint_exists(client):
    """Test that schools endpoints are defined."""
    response = await client.get("/openapi.json")
    schema = response.json()
    paths = schema["paths"]
    assert "/schools/" in paths
    assert paths["/schools/"]["post"] is not None
    assert paths["/schools/"]["get"] is not None


@pytest.mark.asyncio
async def test_ai_tutor_endpoint_exists(client):
    """Test that AI tutor endpoint is defined."""
    response = await client.get("/openapi.json")
    schema = response.json()
    paths = schema["paths"]
    assert "/ai/tutor" in paths
    assert "/ai/context" in paths


@pytest.mark.asyncio
async def test_leaderboard_endpoints_exist(client):
    """Test that leaderboard endpoints are defined."""
    response = await client.get("/openapi.json")
    schema = response.json()
    paths = schema["paths"]
    assert "/leaderboard/school/{school_id}" in paths
    assert "/leaderboard/national" in paths