from app.main import create_app
app = create_app()
from fastapi.testclient import TestClient
client = TestClient(app)

# Test different intents
tests = [
    ('What is the air quality?', 'aqi_query'),
    ('What\'s the temperature?', 'weather_query'),
    ('When is the best time for jogging?', 'recommendation_query'),
    ('Hello', 'general_query'),
]

for question, expected_intent in tests:
    response = client.post('/api/v1/assistant', json={'question': question, 'activity': 'general'})
    if response.status_code == 200:
        data = response.json()
        print(f'Q: {question[:30]}... -> intent: {data["intent"]} (expected: {expected_intent})')
    else:
        print(f'Q: {question[:30]}... -> ERROR: {response.status_code}')