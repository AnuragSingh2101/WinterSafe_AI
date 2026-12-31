# GitHub Release Guide

- **Suggested Description**: Environmental intelligence platform combining Open-Meteo forecasts, deterministic outdoor activity scoring, optional Gemini AI assistant with fallback, and Docker-packaged local AWS Lambda emulation (Floci).
- **Suggested Topics**: `python`, `fastapi`, `react`, `vite`, `tailwindcss`, `recharts`, `gemini-api`, `air-quality`, `recommendation-system`, `serverless`, `aws-lambda`, `docker`, `floci`, `devops`, `applied-ai`
- **Recommended Version**: `v0.1.0` (matches `backend/pyproject.toml`; promote to `v1.0.0` only after live local verification and license selection).
- **Suggested Commit Message**: `feat: finalize WinterSafe AI portfolio release, automation, observability, and docs`
- **Optional Tag Commands** (run manually after reviewing `git status`):
  ```powershell
  git status
  git add .
  git commit -m "feat: finalize WinterSafe AI portfolio release, automation, observability, and docs"
  git tag -a v0.1.0 -m "WinterSafe AI v0.1.0 portfolio release"
  ```
