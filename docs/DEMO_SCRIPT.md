# WinterSafe AI — 3-Minute Demo Video Script

| Timestamp | Screen | Narration & Action |
|-----------|--------|--------------------|
| `0:00–0:20` | README / Title | Introduce WinterSafe AI and the problem of combining winter air-quality and weather forecasts for outdoor planning. |
| `0:20–0:40` | `docs/ARCHITECTURE.md` | Walk through React + Vite → Lambda Function URL (Floci) → Mangum → FastAPI → Open-Meteo / Gemini fallback. |
| `0:40–1:15` | `http://localhost:5173` | Search `New Delhi`, show US AQI, pollutant ledger, weather metrics, and Recharts forecast chart. |
| `1:15–1:45` | Recommendations | Switch between `walking`, `cycling`, and `jogging`; explain the transparent heuristic score (not ML, not medical advice). |
| `1:45–2:10` | AI Assistant | Ask `"Is it safe to walk outside?"`, show grounded response and template fallback when no Gemini key is set. |
| `2:10–2:40` | Terminal | Run `status-local.ps1` and `smoke-test-local-api.ps1`; explain Docker packaging & SHA-256 verification. |
| `2:40–3:00` | Summary | Mention key challenges solved (Docker packaging, `uvicorn` lazy import, `X-Request-ID` logging) and thank viewers. |
