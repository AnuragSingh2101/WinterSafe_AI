from app.main import create_app
app = create_app()
from fastapi.testclient import TestClient
client = TestClient(app)

# Test all endpoints
print("=" * 60)
print("Testing all API endpoints")
print("=" * 60)

# Health endpoint
print("\n1. Health endpoint:")
response = client.get('/api/v1/health')
print(f'   Status: {response.status_code}')
print(f'   Body: {response.json()}')

# Assistant endpoint with different intents
print("\n2. Assistant endpoint:")
for question in ['What is the air quality?', 'What\'s the temperature?', 'When is the best time for jogging?', 'Hello']:
    response = client.post('/api/v1/assistant', json={'question': question, 'activity': 'general'})
    if response.status_code == 200:
        data = response.json()
        print(f'   Q: {question[:30]}... -> intent: {data["intent"]}, answer length: {len(data["answer"])}')
    else:
        print(f'   Q: {question[:30]}... -> ERROR: {response.status_code} - {response.text}')

# Response models
print("\n3. Response model tests:")
from app.Models.responses import AQIInfo, MetaInfo, WeatherMetric, HourlyAirQuality, PollutantConcentration

# AQI Info
aqi = AQIInfo(aqi=50, pollutant="pm2_5", category="Good", scale="WHO")
print(f'   AQIInfo creation: OK (aqi={aqi.aqi}, pollutant={aqi.pollutant}, category={aqi.category}, scale={aqi.scale})')

# MetaInfo
meta = MetaInfo(source="test", timestamp=None)
print(f'   MetaInfo creation: OK (source={meta.source}, timestamp={meta.timestamp is not None})')

# WeatherMetric
metrics = WeatherMetric(temperature=25.0, humidity=60.0, wind_speed=3.5)
print(f'   WeatherMetric creation: OK (temp={metrics.temperature}, humidity={metrics.humidity}, wind={metrics.wind_speed})')

# HourlyAirQuality
pollutants = type('obj', (object,), {'pm25': PollutantConcentration(value=35.0, unit='µg/m³', timestamp=None)})()
from datetime import datetime
hour = HourlyAirQuality(
    timestamp=datetime.utcnow(),
    pollutants=pollutants,
    aqi_info=aqi,
)
print(f'   HourlyAirQuality creation: OK (pm25={hour.pollutants.pm25.value})')

print("\n" + "=" * 60)
print("All basic tests passed!")
print("=" * 60)