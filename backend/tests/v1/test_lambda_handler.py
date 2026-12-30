"""Local tests for AWS Lambda handler (Function URL payload v2.0)."""

import json
import pytest

mangum = pytest.importorskip("mangum", reason="mangum not installed in local environment")


def _function_url_event(method: str, path: str, body: str = "") -> dict:
    return {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {"content-type": "application/json", "host": "example.lambda-url.us-east-1.on.aws"},
        "requestContext": {
            "http": {
                "method": method,
                "path": path,
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "pytest",
            }
        },
        "body": body,
        "isBase64Encoded": False,
    }


def test_lambda_health_endpoint():
    from lambda_function import lambda_handler

    event = _function_url_event("GET", "/api/v1/health")
    response = lambda_handler(event, None)
    assert response["statusCode"] == 200
    payload = json.loads(response["body"])
    assert payload["status"] == "healthy"


def test_lambda_root_endpoint():
    from lambda_function import lambda_handler

    event = _function_url_event("GET", "/")
    response = lambda_handler(event, None)
    assert response["statusCode"] == 200
    payload = json.loads(response["body"])
    assert payload["service"] == "WinterSafe AI"
