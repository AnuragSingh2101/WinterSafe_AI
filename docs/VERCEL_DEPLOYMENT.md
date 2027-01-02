# Vercel Deployment Guide

This guide covers deploying the WinterSafe AI application to Vercel as two separate Hobby projects: one for the React + Vite frontend and one for the FastAPI backend.

## Architecture Overview

The application is split into two Vercel projects:

### Frontend (React + Vite)
- **Framework**: Vite + React 18 + Tailwind CSS
- **Entry point**: `frontend/package.json` → `vite build`
- **Output**: Static assets served from `dist/`
- **Vercel setting**: "Framework Preset" → Vite/React auto-detection
- **Environment variable**: `VITE_API_BASE` (set below)
- **CORS**: Configured for `http://localhost:5173` during development

### Backend (FastAPI + Mangum)
- **Framework**: FastAPI with Mangum adapter for Lambda compatibility
- **Entry point**: `backend/app/main.py` → `create_app()` function
- **ASGI adapter**: Mangum (wraps FastAPI for AWS Lambda compatibility)
- **Python runtime**: 3.12 (native Vercel Python runtime)
- **Dependencies**: See `backend/requirements-prod.txt` (uvicorn excluded - only needed for local dev)

## Backend Configuration

### `backend/vercel.json`
Created to configure the FastAPI entrypoint and request routing.

Key settings:
- **runtime**: `python3.12`
- **functions**: Maps `backend/app/main.py` as the entry point
- **routes**: Routes all paths through the API v1 prefix
- **headers**: Forwards `X-Request-ID` from requests

### `backend/requirements-prod.txt`
Production Lambda dependencies (excludes `uvicorn`):
```
fastapi==0.109.0
httpx==0.27.0
python-dotenv==1.0.1
mangum==0.17.0
```
**Note**: `uvicorn` is deliberately excluded from production requirements. It is only used locally when running `python app.main` directly (guarded by `if __name__ == "__main__"`).

### `backend/pyproject.toml`
Updated to remove `uvicorn` from core dependencies:
```toml
[project]
name = "wintersafe_ai"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "fastapi==0.109.0",
    "httpx==0.27.0",
    "python-dotenv==1.0.1",
    "mangum==0.17.0",
]
```

## Frontend Configuration

### `frontend/package.json`
Standard Vite + React setup with production build.

### `frontend/vite.config.js`
Configured with `@vitejs/plugin-react` 6.4.0 and Vite 8.4.6 (esbuild removed from dependency tree for Windows compatibility).

### `frontend/src/config/api.js`
Centralized API client configuration:

```javascript
const DEFAULT_API_BASE = "http://localhost:8000";

export const API_BASE = normalizeApiBase(import.meta.env.VITE_API_BASE);
export const API_V1_BASE = `${API_BASE}/api/v1`;
```

**Environment variable**: `VITE_API_BASE`
- Development: `http://localhost:8000` (local FastAPI)
- Production: Will be set by Vercel environment variables

## Environment Variables

### Backend (.env.example or Vercel Dashboard)
Set these in the Vercel dashboard for the backend project:

| Variable | Description | Example |
|----------|-------------|---------|
| `ENVIRONMENT` | `development` or `production` | `production` |
| `DEBUG` | Debug mode flag | `False` |
| `CORS_ORIGINS` | Comma-separated origins | `http://localhost:5173,https://your-vercel-url.vercel.app` |

### Frontend (.env.local or Vercel Dashboard)
Set in the Vercel dashboard for the frontend project:

| Variable | Description | Example |
|----------|-------------|---------|
| `VITE_API_BASE` | Base URL for API calls | `https://wintersafe-api.vercel.app` |

## Deployment Steps

### 1. Frontend Vercel Project
1. Create new Vercel project from GitHub repo
2. Framework preset: Vite/React (auto-detected)
3. Add environment variable:
   - Key: `VITE_API_BASE`
   - Value: `https://<backend-project-url>.vercel.app` (or local dev: `http://localhost:8000`)
4. Deploy

### 2. Backend Vercel Project
1. Create new Vercel project from GitHub repo
2. Framework preset: Python (auto-detected)
3. Add `vercel.json` from `backend/` root (already created)
4. Add environment variables in Vercel dashboard:
   - `ENVIRONMENT=production`
   - `DEBUG=False`
   - `CORS_ORIGINS=http://localhost:5173,https://<frontend-url>.vercel.app`
5. Deploy

### 3. Verify Deployment
- Frontend: Visit the Vercel URL, test API calls
- Backend: Test `/api/v1/health` endpoint returns correct response
- End-to-end: Frontend calls should reach the backend via the configured `VITE_API_BASE`

## Important Notes

### uvicorn Exclusion
`uvicorn` is excluded from `requirements-prod.txt` because:
- It is only needed for local development: `python -m uvicorn app.main --host 0.0.0.0 --port 8000`
- Mangum adapter handles the ASGI-to-Lambda adaptation in production
- Including `uvicorn` in production is unnecessary and increases package size

### CORS Configuration
- Frontend origin `http://localhost:5173` is the default dev origin
- For production, add the Vercel frontend URL to `CORS_ORIGINS`
- The `X-Request-ID` header is exposed via `expose_headers=["X-Request-ID"]` in CORS config

### Mangum Adapter
The Mangum adapter (`mangum==0.17.0`) wraps the FastAPI application for AWS Lambda compatibility. Vercel's native Python runtime uses a similar adaptation, so the same Mangum wrapper works seamlessly.

## Troubleshooting

### Common Issues

1. **404 on API routes**: Ensure `vercel.json` routes are correct and the FastAPI app includes the `/api/v1` prefix.

2. **CORS errors**: Verify `CORS_ORIGINS` includes the correct frontend URL. The `X-Request-ID` header must be exposed.

3. **cold start latency**: Mangum + FastAPI cold starts are typically 200-500ms on Vercel's free tier.

4. **Environment variables not loaded**: Ensure variables are set in the Vercel dashboard, not just in `.env.local` (Vercel reads from dashboard for production).

5. **Module not found errors**: Verify `requirements-prod.txt` is consistent with `pyproject.toml` dependencies (both now exclude `uvicorn` from production).