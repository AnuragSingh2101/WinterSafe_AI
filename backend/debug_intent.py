from app.main import create_app
app = create_app()
from fastapi.testclient import TestClient
client = TestClient(app)

# Debug intent classification
from app.api.v1.assistant import _classify_intent

tests = [
    'What is the air quality?',
    'What\'s the temperature?',
    'When is the best time for jogging?',
    'Hello',
]

for question in tests:
    intent = _classify_intent(question)
    print(f'Q: {question[:40]} -> intent: {intent}')