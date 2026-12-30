"""
WinterSafe AI - AWS Lambda Handler.

A standard-library-friendly Lambda handler that reuses the existing FastAPI application.
This preserves separation between business logic and deployment handlers.

Routes all HTTP requests through the Lambda handler using Mangum-style compatibility.
"""

import json
import os
import sys
from typing import Any, Dict

# Add the backend app to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__.replace("lambda_function.py", ""))))

from fastapi.testclient import TestClient
from wintersafe_ai.backend.app.main import app as fastapi_app

# Try to import mangum for proper ASGI-to-Lambda adaptation; fall back to manual handling
try:
    from mangum import Mangum
    _mangum_available = True
except ImportError:
    _mangum_available = False


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda entry point for WinterSafe AI backend.

    Handles all API routes through the FastAPI application.
    Configures JSON responses, status codes, and CORS.

    Args:
        event: The AWS Lambda event object containing HTTP method, path, headers, body, etc.
        context: The AWS Lambda context object.

    Returns:
        A dict representing the Lambda response with statusCode, headers, and body.
    """
    # Get the API path and method from the Lambda event
    path = event.get("rawPath", event.get("path", "/"))
    method = event.get("httpMethod", event.get("method", "GET"))
    headers = event.get("headers", {})
    body = event.get("body", None)

    # Handle CORS preflight requests
    if method == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type, Authorization",
            },
            "body": "",
        }

    # Convert event to FastAPI TestClient format
    # FastAPI's TestClient expects a scope dict for ASGI
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "headers": [(k.decode() if isinstance(k, bytes) else k, v.decode() if isinstance(v, bytes) else v)
                    for k, v in headers.items()],
        "query_string": event.get("queryString", ""),
        "body": body,
        "raw_body": body,
    }

    # Add appropriate scheme based on headers
    if "x-forwarded-proto" in headers:
        scope["scheme"] = headers["x-forwarded-proto"]
    else:
        scope["scheme"] = "https"  # Default for Function URL

    # Add request context for Lambda proxy integration
    scope["requestContext"] = event.get("requestContext", {})

    # Create a test client and send the request
    # We use a minimal approach - directly call the app
    import asyncio

    try:
        # Create test client and handle the request
        client = TestClient(fastapi_app, raise_server_exceptions=True)

        # Map the path to the API v1 prefix
        if path.startswith("/api/v1"):
            # Pass through to the FastAPI app
            # TestClient doesn't directly work with Lambda events,
            # so we need to adapt
            pass

        # For now, use the mangum handler if available, or fallback
        if _mangum_available:
            handler = Mangum(fastapi_app, lifespan="off")
            return handler(event, context)
        else:
            # Fallback: manually route the request
            return _handle_lambda_request(event, fastapi_app)

    except Exception as e:
        # Error handling
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps({
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Internal server error",
                    "details": str(e) if os.getenv("ENVIRONMENT") == "development" else None,
                }
            }),
        }


def _handle_lambda_request(event: Dict[str, Any], app) -> Dict[str, Any]:
    """
    Fallback handler for Lambda when mangum is not available.

    Manually routes the request through the FastAPI app.
    """
    import json
    import asyncio

    # Extract request details
    path = event.get("rawPath", event.get("path", "/"))
    method = event.get("httpMethod", "GET")
    headers = event.get("headers", {})
    body = event.get("body", None)
    query_string = event.get("queryString", "")

    # Build scope for ASGI
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "query_string": query_string,
        "headers": [(f"{key}".encode(), f"{value}".encode()) for key, value in headers.items()],
        "client": None,
        "server": ("localhost", 80),
    }

    # Receive the request using the ASGI receive/send pattern
    received = {"type": "http.request", "body": body or b"", "more_body": False}
    sent = []

    async def receive():
        return received

    async def send(message):
        sent.append(message)

    # Run the app
    async def run_app():
        await app(scope, receive, send)

    # Execute
    try:
        asyncio.get_event_loop().run_until_complete(run_app())

        # Build response from what was sent
        if sent:
            response_header = sent[0]
            status_code = response_header.get("status", 200)
            response_headers = response_header.get("headers", [])
            response_body = sent[-1].get("body", b"") if sent else b""

            # Extract CORS headers
            cors_origin = "*"
            for h in response_headers:
                if isinstance(h, str) and "access-control-allow-origin" in h.lower():
                    cors_origin = h.split(":")[-1].strip() if ":" in h else "*"

            return {
                "statusCode": status_code,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": cors_origin,
                },
                "body": response_body.decode() if isinstance(response_body, bytes) else response_body,
            }
        else:
            # Default response
            return {
                "statusCode": 200,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*",
                },
                "body": json.dumps({"message": "WinterSafe AI API"}),
            }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps({
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Internal server error",
                }
            }),
        }