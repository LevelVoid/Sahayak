from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from main import app


def test_api_eligibility_returns_matched_schemes() -> None:
    app.state.db_pool = MagicMock()
    mock_result = {
        "status": "matched",
        "count": 1,
        "schemes": [
            {
                "slug": "ira-wrflsncs",
                "scheme_name": "Immediate Relief Assistance",
                "level": "State",
                "state": "Puducherry",
                "benefits": "Financial assistance of Rs 1,00,000.",
                "eligibility": "Age 18-60 years.",
                "application": "Visit Department of Fisheries.",
                "documents": "Aadhaar Card. Residential Certificate.",
                "similarity": 0.89,
            }
        ],
    }

    with (
        patch("main.check_scheme_eligibility", new=AsyncMock(return_value=mock_result)),
        patch(
            "main.verify_and_localize_schemes",
            new=AsyncMock(return_value=mock_result["schemes"]),
        ),
    ):
        client = TestClient(app)
        resp = client.post(
            "/api/eligibility",
            json={
                "state": "Puducherry",
                "age": 35,
                "gender": "male",
                "need_summary": "missing fisherman family relief",
                "language": "hi",
            },
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "matched"
    assert body["count"] == 1
    assert body["schemes"][0]["slug"] == "ira-wrflsncs"
    assert body["sms_status"] == "not_requested"
