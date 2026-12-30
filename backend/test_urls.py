from app.main import create_app
app = create_app()
from fastapi.testclient import TestClient
client = TestClient(app)

# Test all relevant endpoints
endpoints = [
    '/docs',
    '/api/docs',
    '/api/openapi.json',
    '/openapi.json',
    '/redoc',
]

for ep in endpoints:
    try:
        response = client.get(ep)
        print(f'{ep}: {response.status_code}', end='')
        if response.status_code == 200:
            print(f' (content length: {len(response.text)})')
        else:
            print()
    except Exception as e:
        print(f'{ep}: ERROR - {e}')

# Also test the health endpoint to confirm API is working
print()
response = client.get('/api/v1/health')
print(f'/api/v1/health: {response.status_code}')