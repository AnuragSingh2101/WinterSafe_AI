#!/usr/bin/env python
import sys
sys.path.insert(0, '.')

from app.main import create_app
app = create_app()
from fastapi.testclient import TestClient
client = TestClient(app)

endpoints = [
    '/api/v1/health',
    '/api/v1/air-quality?city=Delhi',
    '/api/v1/weather?city=Delhi',
    '/api/v1/recommendations?city=Delhi',
]

for ep in endpoints:
    try:
        r = client.get(ep)
        print(f'{ep}: Status={r.status_code}', end='')
        if r.status_code == 200:
            print(f', AQI={r.json().get("aqi_info", {}).get("aqi", "N/A")}')
        else:
            print(f', Error={r.text[:100]}')
    except Exception as e:
        print(f'{ep}: Exception={e}')