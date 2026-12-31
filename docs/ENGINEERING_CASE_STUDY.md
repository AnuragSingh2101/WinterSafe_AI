# WinterSafe AI — Engineering Case Study

## Problem & Objective
Urban winter residents often struggle to interpret raw pollutant concentrations and hourly weather forecasts together. WinterSafe AI combines Open-Meteo data, transparent heuristic suitability scoring, and optional Gemini explanations inside a locally emulated AWS Lambda architecture.

## Key Verified Engineering Challenges & Fixes
1. **Recommendation Engine `Decimal` & `None` Bugs**: Fixed `Decimal("50 + ...")` expression crash and guarded against `weather_discomfort=None` so missing data never becomes zero pollution.
2. **Windows Vite/esbuild Temp-File Error**: Upgraded Vite `5.4.21` → `8.4.6` and `@vitejs/plugin-react` `4.7.0` → `6.4.0`, removing esbuild from the build path and resolving Windows permission denials.
3. **Windows Cross-Platform Pip Errors**: Replaced host `pip install --target` with a 3-file Docker pipeline (`package-lambda-docker.ps1`, `build-lambda.sh`, `validate-lambda.py`) running inside `public.ecr.aws/lambda/python:3.12`.
4. **Minimal Container Missing `find`**: Replaced `find` calls in `build-lambda.sh` with Python stdlib `os.walk` + `shutil.rmtree` inside `validate-lambda.py`.
5. **Hidden Lambda Runtime Dependency (`uvicorn`)**: Moved `import uvicorn` inside `if __name__ == "__main__":` in `backend/app/main.py` so Lambda imports cleanly without Uvicorn.
6. **Silent Application Logs**: Identified that no request-logging middleware existed and Floci 2.7.0 leaves CloudWatch `storedBytes=0`; added idempotent JSON stdout logging with `X-Request-ID` and documented Docker logs as the local fallback.
7. **Stale Artifact Risk**: Added SHA-256 checksum gating in `deploy-local-lambda.ps1` and idempotent orchestration in `start-local.ps1`.
