# WinterSafe AI — Deployment Architecture

## 1. Traditional vs. Serverless FastAPI

- **Local Development**: `python -m uvicorn app.main:app --reload` runs a persistent ASGI server on `http://localhost:8000`.
- **Serverless (Floci / AWS Lambda)**: `backend/lambda_function.py` wraps FastAPI with `Mangum(fastapi_app, lifespan="off")`, translating Lambda Function URL payload v2.0 events into ASGI requests.

## 2. Docker-Based Packaging Pipeline

```mermaid
flowchart LR
    Src["backend/lambda_function.py<br/>backend/app/<br/>requirements-prod.txt"] --> Docker["Docker (linux/amd64)<br/>public.ecr.aws/lambda/python:3.12"]
    Docker --> Pip["build-lambda.sh<br/>pip install -> /tmp/build"]
    Pip --> Val["validate-lambda.py<br/>cleanup + zipfile + checks"]
    Val --> Run["Subprocess Runtime Check<br/>health-event.json (no GEMINI_API_KEY)"]
    Run --> Copy["docker cp -> Candidate ZIP"]
    Copy --> Hash["Promote wintersafe-lambda.zip<br/>+ SHA256 checksum"]
```

Packaging inside `public.ecr.aws/lambda/python:3.12` avoids Windows cross-platform pip permission issues and guarantees Linux `manylinux2014_x86_64` CPython 3.12 binaries (such as `pydantic_core`).

## 3. Idempotent Local Automation Workflow

```mermaid
flowchart TD
    Start["start-local.ps1"] --> Init["init-local-infra.ps1<br/>(Docker + Floci + IAM)"]
    Init --> Check{"Artifact valid<br/>& fresh?"}
    Check -->|"No"| Build["package-lambda-docker.ps1"]
    Check -->|"Yes"| Deploy["deploy-local-lambda.ps1"]
    Build --> Deploy
    Deploy --> Url["configure-local-url.ps1<br/>(URL + DNS check)"]
    Url --> Sync["Update frontend/.env.local<br/>(VITE_API_BASE)"]
    Sync --> Smoke{"RunSmokeTests?"}
    Smoke -->|"Yes"| Test["smoke-test-local-api.ps1"]
    Smoke -->|"No"| FE["npm run dev (localhost:5173)"]
    Test --> FE
```

- **Shared env helper**: `infrastructure/scripts/local-env.ps1` scopes dummy credentials (`test`/`test`) and `AWS_ENDPOINT_URL=http://localhost:4566` strictly to the current PowerShell process.
- **Artifact integrity**: `deploy-local-lambda.ps1` rejects missing, empty, or SHA-256 mismatched `wintersafe-lambda.zip` artifacts.
- **Docker Compose**: `infrastructure/docker-compose.yml` binds `127.0.0.1:4566:4566` only, mounts `/var/run/docker.sock` (required by Floci to spawn Lambda runtime containers; local dev only), and configures `floci-data:/app/data`.

## 4. Floci vs. Real AWS Comparison

| Capability | Local Floci 2.7.0 | Real AWS |
|------------|-------------------|----------|
| Lambda runtime | Python 3.12 Docker containers | AWS-managed Firecracker microVMs |
| IAM enforcement | Disabled locally | Enforced least-privilege IAM |
| CloudWatch Logs | Log group/streams exist; `storedBytes=0` | Native stdout/stderr ingestion |
| Persistence | In-memory Lambda state (restored by `start-local.ps1`) | Durable managed service state |
| Function URL DNS | Windows `hosts` entry -> `127.0.0.1` | Public AWS Route 53 DNS |
