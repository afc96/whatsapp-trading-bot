from dataclasses import replace

from app import create_app
from config import settings
from models.db import DatabaseError


def test_order_endpoint_rejects_invalid_quantity_before_database_call():
    app = create_app(replace(settings, environment="development", enable_demo_api=True))
    client = app.test_client()

    response = client.post(
        "/api/orders",
        json={
            "phone": "+263771000001",
            "symbol": "ECO",
            "order_type": "BUY",
            "quantity": "not-a-number",
        },
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "quantity must be a positive integer"


def test_database_errors_return_judge_friendly_json():
    app = create_app()

    @app.route("/test-database-error")
    def test_database_error():
        raise DatabaseError("simulated connection failure")

    client = app.test_client()
    response = client.get("/test-database-error")

    assert response.status_code == 503
    assert response.get_json()["error"] == "database_unavailable"
