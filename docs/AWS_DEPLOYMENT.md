# WinterSafe AI — AWS Deployment Guide

## Architecture
`AWS Amplify Hosting (React/Vite)` → `Lambda Function URL (Payload v2.0)` → `AWS Lambda (Python 3.12 + FastAPI + Mangum)` → `Open-Meteo APIs` & `Gemini REST API`

> **Cost disclaimer:** AWS Free Tier limits may cover low hobby/hackathon traffic, but AWS usage is **not guaranteed to be free**. Always configure an AWS Budgets billing alert before deploying.

## 1. Prerequisites & IAM
- An AWS account with billing alerts enabled.
- An IAM execution role for Lambda with the managed policy `AWSLambdaBasicExecutionRole` (for CloudWatch Logs).

## 2. Build the Lambda Deployment Package
From the repository root in Windows PowerShell:
```powershell
.\backend\build_lambda.ps1
```
This creates `wintersafe-lambda.zip` containing:
- `lambda_function.py` (at ZIP root)
- `app/` (FastAPI application, excluding tests, caches, and `.env` files)
- Linux `x86_64` / Python 3.12 production dependencies from `backend/requirements-prod.txt`

## 3. Lambda Configuration
- **Runtime:** Python 3.12
- **Architecture:** `x86_64`
- **Handler:** `lambda_function.lambda_handler`
- **Timeout:** 30 seconds
- **Memory:** 256 MB (adjust as needed)
- **Environment variables:**
  - `ENVIRONMENT` = `production`
  - `DEBUG` = `False`
  - `CORS_ORIGINS` = `https://<your-amplify-domain>.amplifyapp.com`
  - `GEMINI_API_KEY` = `<your-gemini-api-key>` *(optional — falls back to template engine if unset)*
  - `GEMINI_MODEL` = `gemini-2.0-flash`

## 4. Function URL Configuration
- **Auth type:** `NONE` (public browser endpoint)
- **Payload format:** `2.0`
- **CORS:** Allow your exact Amplify origin (`https://<your-amplify-domain>.amplifyapp.com`), methods `GET, POST, OPTIONS`, header `Content-Type`.

> **Security note:** CORS only restricts browser cross-origin calls; it does **not** authenticate or protect a public Lambda Function URL from direct script abuse or quota exhaustion. Monitor invocations and set concurrency limits / billing alerts.

## 5. AWS Amplify Hosting
1. Connect your GitHub repository to AWS Amplify.
2. Amplify automatically detects `amplify.yml` (`appRoot: frontend`, `npm ci`, `npm run build`, output `dist`).
3. Set the Amplify build environment variable:
   - `VITE_API_BASE` = `https://<your-function-url>.lambda-url.<region>.on.aws`
   - Never expose `GEMINI_API_KEY` as a `VITE_` variable.
4. Set Node.js version to `20` or `22` / `24` (required by Vite 8).

## 6. CloudWatch Logging & Verification
- Lambda logs automatically stream to `/aws/lambda/<function-name>` in CloudWatch.
- Verify after deployment:
  ```powershell
  curl https://<your-function-url>/api/v1/health
  curl "https://<your-function-url>/api/v1/air-quality?city=Delhi"
  ```

## 7. Resource Cleanup
To stop any ongoing charges:
1. Delete the Amplify app in the AWS Amplify console.
2. Delete the Lambda function and its Function URL.
3. Delete the CloudWatch log group `/aws/lambda/<function-name>`.
4. Delete the Lambda IAM execution role if unused.
