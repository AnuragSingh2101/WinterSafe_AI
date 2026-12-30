from app.main import create_app
app = create_app()
from fastapi.testclient import TestClient
client = TestClient(app)

# Test all endpoints
print('Testing /api/v1/health')
r = client.get('/api/v1/health')
print(f'  Status: {r.status_code}')

print('Testing /api/v1/air-quality?city=Delhi')
r = client.get('/api/v1/air-quality?city=Delhi')
print(f'  Status: {r.status_code}')
if r.status_code != 200:
    print(f'  Body: {r.text[:200]}')

print('Testing /api/v1/weather?city=Delhi')
r = client.get('/api/v1/weather?city=Delhi')
print(f'  Status: {r.status_code}')

print('Testing /api/v1/analysis?city=Delhi')
r = client.get('/api/v1/analysis?city=Delhi')
print(f'  Status: {r.status_code}')

print('Testing /api/v1/recommendations?city=Delhi')
r = client.get('/api/v1/recommendations?city=Delhi')
print(f'  Status: {r.status_code}')

print('Testing /api/v1/assistant')
r = client.post('/api/v1/assistant', json={'question': 'What is the air quality?', 'activity': 'general'})
print(f'  Status: {r.status_code}')
if r.status_code == 200:
    data = r.json()
    print(f'  Intent: {data.get("intent")}')