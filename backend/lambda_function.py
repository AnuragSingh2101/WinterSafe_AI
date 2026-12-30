"""
WinterSafe AI - AWS Lambda Handler.

Uses Mangum as the ASGI-to-Lambda adapter for AWS Lambda Function URL
(payload format version 2.0) and API Gateway HTTP APIs.

Handler: lambda_function.lambda_handler
Recommended runtime: python3.12 (compatible with python3.11+)
"""

import os
import sys

# Ensure backend directory is on sys.path for `from app.main import app`
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from mangum import Mangum  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402

# Mangum handler configured for Lambda Function URL / HTTP API (lifespan off)
lambda_handler = Mangum(fastapi_app, lifespan="off")
