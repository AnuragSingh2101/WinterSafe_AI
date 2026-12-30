from app.main import create_app
app = create_app()
from fastapi.testclient import TestClient
client = TestClient(app)

# Test docs endpoint
response = client.get('/docs')
print(f'/docs status: {response.status_code}')
if response.status_code != 200:
    print(f'/docs body: {response.text[:300]}')

# Test openapi.json
response = client.get('/openapi.json')
print(f'/openapi.json status: {response.status_code}')
if response.status_code == 200:
    data = response.json()
    print(f'/openapi.json paths count: {len(data.get("paths", {}))}')
    print(f'/openapi.json tags: {list(data.get("tags", []))}')