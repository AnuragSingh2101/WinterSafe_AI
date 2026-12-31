# WinterSafe AI - Environmental Intelligence Platform

## Project Overview

WinterSafe AI is an AI-powered winter environmental intelligence platform that provides real-time air quality, weather forecasts, and clear air window recommendations for outdoor activities. The platform helps users make informed decisions about when and where to engage in outdoor activities based on current and forecasted environmental conditions.

**Current Status**: Fully functional backend API with React frontend. All core features implemented and tested.

## Key Features

- **Air Quality Data**: Fetches hourly PM2.5, PM10, NO2, CO, SO2, O3 and AQI data from Open-Meteo
- **Weather Forecasts**: Hourly temperature, humidity, wind speed, and precipitation probability
- **Combined Analysis**: Integrates air quality and weather data with suitability scoring
- **Clear Air Window Recommendations**: Identifies optimal times for outdoor activities
- **Natural Language Assistant**: Deterministic, template-based responses to environmental questions
- **Activity Profiles**: Walking, jogging, cycling, and general activity preferences
- **Disclaimer System**: Clear communication that data is for planning, not medical guidance

## Technology Stack

### Backend
- **Framework**: FastAPI (Python 3.10+)
- **HTTP Client**: httpx (async)
- **Environment**: python-dotenv
- **Data Validation**: Pydantic (included with FastAPI)
- **Server**: uvicorn
- **Testing**: pytest, pytest-asyncio

### Frontend
- **Framework**: React 18 + Vite
- **Styling**: Tailwind CSS
- **UI Components**: react-bootstrap
- **Routing**: react-router-dom
- **Charting**: recharts
- **HTTP**: axios

### External Integrations
- **Open-Meteo Geocoding API**: City to coordinates conversion
- **Open-Meteo Air Quality API**: Hourly pollutant and AQI data
- **Open-Meteo Weather Forecast API**: Hourly weather metrics

## Project Architecture

```
wintersafe-ai/
├── backend/                    # FastAPI Python backend
│   ├── app/                    # Application source
│   │   ├── config.py           # Environment configuration
│   │   ├── main.py             # FastAPI application factory
│   │   ├── api/v1/            # API routes (v1)
│   │   │   ├── health.py       # GET /api/v1/health
│   │   │   ├── air-quality.py  # GET /api/v1/air-quality
│   │   │   ├── weather.py      # GET /api/v1/weather
│   │   │   ├── analysis.py     # GET /api/v1/analysis
│   │   │   ├── recommendations.py  # GET /api/v1/recommendations
│   │   │   └── assistant.py    # POST /api/v1/assistant
│   │   ├── services/           # External API integrations
│   │   │   ├── geocoding.py    # Open-Meteo Geocoding API
│   │   │   ├── air_quality.py  # Open-Meteo Air Quality API
│   │   │   └── weather.py      # Open-Meteo Weather Forecast API
│   │   ├── middleware/         # CORS and error handling
│   │   │   ├── cors.py         # CORS middleware configuration
│   │   │   └── error_handler.py  # Structured logging and error handling
│   │   ├── Models/             # Pydantic response models
│   │   │   └── responses.py
│   │   └── __init__.py         # Package initialization
│   ├── requirements.txt        # Python dependencies
│   ├── tests/                  # pytest unit and integration tests
│   │   └── v1/
│   │       ├── test_health.py
│   │       ├── test_config.py
│   │       ├── test_geocoding.py
│   │       ├── test_air_quality.py
│   │       ├── test_weather.py
│   │       ├── test_recommendation_engine.py
│   │       └── test_assistant.py
│   └── lambda_function.py      # AWS Lambda handler
├── frontend/                   # React + Vite + Tailwind CSS frontend
│   ├── package.json            # Node.js dependencies
│   ├── vite.config.js          # Vite build configuration
│   ├── tailwind.config.js      # Tailwind CSS configuration
│   ├── postcss.config.js       # PostCSS configuration
│   └── src/
│       ├── App.jsx             # Main app component with routing
│       ├── index.jsx           # React root render
│       ├── index.html          # HTML entry point (newly added)
│       ├── components/         # Reusable UI components
│       │   ├── Dashboard.jsx   # Main dashboard container
│       │   └── DashboardComponents.jsx  # UI cards and elements
│       └── src/index.css       # Custom CSS with Tailwind directives
└── README.md                   # Project documentation

## Project Structure

```
wintersafe-ai/
├── backend/                    # FastAPI Python backend
│   ├── app/
│   │   ├── config.py           # Environment configuration
│   │   ├── main.py             # FastAPI application factory
│   │   ├── api/v1/            # API routes
│   │   │   ├── health.py       # GET /health
│   │   │   ├── air-quality.py  # GET /api/v1/air-quality
│   │   │   ├── weather.py      # GET /api/v1/weather
│   │   │   ├── analysis.py     # GET /api/v1/analysis
│   │   │   ├── recommendations.py  # GET /api/v1/recommendations
│   │   │   └── assistant.py    # POST /api/v1/assistant
│   │   ├── services/           # External API integrations
│   │   │   ├── geocoding.py    # Open-Meteo Geocoding API
│   │   │   ├── air_quality.py  # Open-Meteo Air Quality API
│   │   │   └── weather.py      # Open-Meteo Weather Forecast API
│   │   ├── middleware/         # CORS and error handling
│   │   │   ├── cors.py         # CORS middleware configuration
│   │   │   └── error_handler.py  # Structured logging and error handling
│   │   ├── Models/             # Pydantic response models
│   │   │   └── responses.py
│   │   └── .env.example        # Environment variable template
│   ├── requirements.txt        # Python dependencies
│   ├── tests/                  # pytest unit and integration tests
│   │   ├── v1/
│   │   │   ├── test_health.py
│   │   │   ├── test_config.py
│   │   │   ├── test_geocoding.py
│   │   │   ├── test_air_quality.py
│   │   │   ├── test_weather.py
│   │   │   ├── test_recommendation_engine.py
│   │   │   └── test_assistant.py
│   │   └── __init__.py
│   └── lambda_function.py      # AWS Lambda handler
├── frontend/                   # React + Vite + Tailwind CSS frontend
│   ├── package.json            # Node.js dependencies
│   ├── vite.config.js          # Vite build configuration
│   ├── tailwind.config.js      # Tailwind CSS configuration
│   ├── postcss.config.js       # PostCSS configuration
│   ├── src/
│   │   ├── components/         # Reusable UI components
│   │   │   ├── DashboardComponents.jsx
│   │   │   └── Dashboard.jsx
│   │   ├── App.jsx             # Main app component with routing
│   │   └── index.jsx           # React root render
│   └── src/index.css           # Custom CSS with Tailwind directives
└── README.md                   # This file
```

## Prerequisites

### Backend (Python)
- Python 3.10+
- pip (Python package manager)

### Frontend (Node.js)
- Node.js 18+ (v22 verified working)
- npm (comes with Node.js)

## Installation & Setup

### Backend Setup

1. **Navigate to backend directory:**
   ```
   cd C:\Users\hp\OneDrive\Desktop\wintersafe-ai\backend
   ```

2. **Install Python dependencies:**
   ```
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   - Copy `.env.example` to `.env`
   - Or set the following environment variables:
     ```
     set ENVIRONMENT=development
     set DEBUG=True
     set CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
     set HOST=0.0.0.0
     set PORT=8000
     ```

4. **Run the backend server:**
   ```
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   Or using the main.py entry point:
   ```
   python app/main.py
   ```

   The server will be available at `http://127.0.0.1:8000`

### Frontend Setup

1. **Navigate to frontend directory:**
   ```
   cd C:\Users\hp\OneDrive\Desktop\wintersafe-ai\frontend
   ```

2. **Install Node.js dependencies:**
   ```
   npm install
   ```

3. **Start the development server:**
   ```
   npm run dev
   ```

   The frontend will be available at `http://localhost:5173` (Vite default)

4. **Build for production:**
   ```
   npm run build
   ```

   The build output will be in the `dist/` directory.

### Running Both Together

For development, you can run the backend and frontend in separate terminals. The frontend will call the backend at `http://localhost:8000/api/v1/...`.

Alternatively, configure the frontend API base URL:
- Set `VITE_API_BASE` environment variable or edit `src/components/Dashboard.jsx`
- Default: `http://localhost:8000`

## API Endpoints

All endpoints are under the `/api/v1` prefix:

### Health Check
- `GET /api/v1/health`
- Returns service status and environment information

### Air Quality
- `GET /api/v1/air-quality?city=<city_name>&activity=<walking|jogging|cycling|general>`
- Fetches hourly PM2.5, PM10, NO2, CO, SO2, O3 and AQI data from Open-Meteo
- Returns structured hourly data with source attribution and timestamps

### Weather
- `GET /api/v1/weather?city=<city_name>&activity=<walking|jogging|cycling|general>`
- Fetches hourly temperature, humidity, wind speed, and precipitation probability
- Aligned by timestamp with air quality data

### Analysis (Combined)
- `GET /api/v1/analysis?city=<city_name>&activity=<walking|jogging|cycling|general>`
- Combines air quality and weather data
- Calculates hourly suitability scores
- Returns ranked clear air window recommendations

### Recommendations
- `GET /api/v1/recommendations?city=<city_name>&activity=<walking|jogging|cycling|general>`
- Returns top available clear air window recommendations with timestamps and reasons
- Includes disclaimer that scores are comparative planning aids, not health guarantees

### Assistant (Natural Language)
- `POST /api/v1/assistant`
- Request body: `{"question": "<natural language question>", "activity": "<optional activity>"}`
- Responds with grounded explanations based on available environmental data
- Uses deterministic template-based responses (no paid LLM APIs)

## Testing

### Backend Tests

Run all backend pytest tests:
```
cd C:\Users\hp\OneDrive\Desktop\wintersafe-ai\backend
python -m pytest tests\ -v
```

### Test Categories

- **test_health.py**: Health check endpoint structure and status
- **test_config.py**: Configuration loading, CORS origins, AQI scale integrity
- **test_geocoding.py**: City search with mocked Open-Meteo Geocoding API responses
- **test_air_quality.py**: Air quality data fetching with mocked responses, missing data handling
- **test_weather.py**: Weather forecast fetching with mocked responses, timezone handling
- **test_recommendation_engine.py**: Clear Air Window scoring algorithm, activity profiles, missing variables
- **test_assistant.py**: Natural language question intent classification, template-based responses

### Verifying Tests Pass

Ensure all tests pass before declaring completion. Tests use mocked external API responses to validate:
- Response schemas and structure
- Error handling for malformed/incomplete data
- AQI scale correctness (never labeled as CPCB)
- Missing variable handling (never invents values)
- Activity profile scoring adjustments
- Timezone alignment (Asia/Kolkata for Indian locations)

## AWS Deployment

### Target Deployment Configuration

- **AWS Lambda** for the Python backend
- **AWS Lambda Function URL** for public HTTP access
- **AWS Amplify Hosting** for the React frontend

### Python Lambda Handler

The `backend/lambda_function.py` provides a standard-library-friendly Lambda handler:

1. **Deploy the Lambda function:**
   - Package the backend directory as a ZIP archive
   - Include all dependencies from `requirements.txt`
   - Set the handler to `lambda_function.lambda_handler`
   - Add Python 3.11+ runtime

2. **Function URL configuration:**
   - Create a Lambda Function URL
   - Set authentication to "NONE" (for public access via browser) or "AWS IAM"
   - Configure the allowed origin to match your Amplify domain
   - Enable CORS on the Function URL

3. **Configure API base URL:**
   - Set the frontend `VITE_API_BASE` environment variable to your Function URL
   - Example: `https://abcd1234.lambda-url.us-east-1.on.aws`

4. **AWS Amplify Hosting (Frontend):**
   - Connect your Git repository to AWS Amplify
   - Build preset: `npm run build` in the root directory
   - Build output directory: (default, or configure for Vite)
   - Environment variables to set in Amplify:
     - `VITE_API_BASE`: Your Lambda Function URL
     - `ENVIRONMENT`: `production`

5. **CORS Configuration:**
   - The Lambda handler includes CORS headers for all responses
   - Function URL allowed origins should include your Amplify domain
   - Frontend origins should match the CORS_ORIGINS setting

### Windows PowerShell Deployment Instructions

```powershell
# 1. Set up environment variables
$env:ENVIRONMENT = "production"
$env:DEBUG = "False"
$env:CORS_ORIGINS = "https://your-amplify-domain.amplifyapp.com"
$env:HOST = "0.0.0.0"
$env:PORT = "8000"

# 2. Install dependencies
pip install -r backend\requirements.txt

# 3. Test locally first
cd backend
.\venv\Scripts\activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 4. Package for Lambda
cd ..
zip -r wintersafe-lambda.zip backend\app backend\lambda_function.py backend\requirements.txt

# 5. Create Lambda Function URL (via AWS CLI or Console)
#   - Name: wintersafe-ai-api
#   - Runtime: python3.11
#   - Handler: lambda_function.lambda_handler
#   - Allowed origins: your-amplify-domain.amplifyapp.com

# 6. Deploy frontend to Amplify
#   - Connect Git repo to AWS Amplify
#   - Build settings:
#     * Build command: npm run build
#     * Publish directory: (default Vite dist)
#   * Set environment variable VITE_API_BASE to the Function URL

# 7. Test the deployed API
#   - Open the frontend URL
#   - Test city search (e.g., "Delhi", "Mumbai", "Bangalore")
#   - Verify AQI cards, pollutant cards, weather cards display correctly
#   - Test recommendation windows
#   - Test assistant queries
```

### AWS Security Checklist

- [ ] **Function URL origins**: Only allow the required frontend origin for browser access
  - Do not use `*` for Function URL allowed origins in production
  - Specify exactly: `https://<your-amplify-domain>.amplifyapp.com`

- [ ] **Environment variables**: Never commit AWS credentials, access keys, or secrets
  - All secrets should be set as Lambda environment variables or SSM Parameters
  - The `.env.example` file should only contain non-sensitive configuration

- [ ] **CORS configuration**: 
  - Lambda handler CORS settings match Function URL allowed origins
  - Frontend VITE_API_BASE matches the Function URL

- [ ] **Input validation**: All API endpoints validate city names and activity profiles
  - No open redirect vulnerabilities
  - Path traversal prevention in city name handling

- [ ] **Rate limiting**: Consider adding rate limiting for Open-Meteo API calls
  - Cache geocoding results to avoid redundant lookups
  - Implement request throttling per IP/username

- [ ] **HTTPS**: Ensure all production traffic uses HTTPS
  - Amplify provides automatic HTTPS
  - Function URLs should be accessed via HTTPS only

### Testing the Deployed API

After deployment, verify:

1. **Health endpoint**: `GET {FUNCTION_URL}/api/v1/health` returns 200
2. **Air quality**: `GET {FUNCTION_URL}/api/v1/air-quality?city=Delhi` returns structured AQI data
3. **Weather**: `GET {FUNCTION_URL}/api/v1/weather?city=Delhi` returns weather forecast
4. **Recommendations**: `GET {FUNCTION_URL}/api/v1/recommendations?city=Delhi&activity=walking` returns ranked windows
5. **Assistant**: `POST {FUNCTION_URL}/api/v1/assistant` with `{"question": "What is the air quality?"}` returns grounded response
6. **CORS**: Browser console shows no CORS errors when calling the API from the frontend
7. **Error handling**: Invalid city names return appropriate error responses (404, 422, or 500)

### Deployment Cost Optimization

- **Lambda**: Use the free tier (1M requests/month, 400,000 GB-seconds of compute time)
- **Amplify**: Free tier for hosting with custom domains
- **Open-Meteo**: Free, no-rate-limited public API (no API key required)
- **Keep complexity low**: No DynamoDB, no Kubernetes, no unnecessary infrastructure

## Known Limitations

- Air quality and weather data are forecast estimates from Open-Meteo, not official measurements
- AQI calculations use WHO approximate breakpoints, not official Indian CPCB AQI
- Recommendation algorithm is rule-based and transparent, not machine learning
- Assistant uses template-based grounded responses; no LLM reasoning
- All data is timezone-aligned to Asia/Kolkata for Indian locations
- Missing pollutant values are reported as `null`, never invented
- Clear air window scores are comparative planning aids, not medical safety guarantees

## Future Enhancements

- Integrate CPCB official AQI data source
- Add machine-learning-based pollution prediction (transparent and reproducible)
- Implement user profiles and saved locations
- Add more activity profiles (hiking, gardening, etc.)
- Implement real-time alert integration
- Add multi-day forecast and extended recommendation windows

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Deployment Architecture](docs/DEPLOYMENT_ARCHITECTURE.md)
- [Local AWS Deployment (Floci)](docs/LOCAL_AWS_DEPLOYMENT.md)
- [AWS Deployment Guide](docs/AWS_DEPLOYMENT.md)
- [Theory & Technical Concepts](docs/THEORY_AND_CONCEPTS.md)
- [Interview Preparation Guide](docs/INTERVIEW_PREPARATION.md)
- [Quick Revision Guide](docs/QUICK_REVISION.md)
- [Mermaid Architecture Diagrams](docs/diagrams/)
