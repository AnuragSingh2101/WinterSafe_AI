# WinterSafe AI — Final Release Checklist

## Verified in Sandbox
- [x] Frontend production build passes (`vite build`, 460 modules, 1.03s)
- [x] PowerShell AST syntax passes for all scripts in `infrastructure/scripts/*.ps1`
- [x] `.gitignore` excludes `.env`, `.env.local`, `.venv`, `node_modules`, `dist`, `infrastructure/artifacts/`, `*.zip`
- [x] README.md, CHANGELOG.md, ADRs, case study, diagrams (14 `.mmd`), theory, interview, demo, and portfolio docs created

## Pending Local Execution (User)
- [ ] Run `python -m pytest tests/v1 -v --tb=short` inside `backend/.venv`
- [ ] Run `npm --prefix frontend audit` and `npm --prefix frontend audit --omit=dev`
- [ ] Run `start-local.ps1 -ForceRebuild -RunSmokeTests` to repackage & redeploy Phase 6C.8/7A backend changes
- [ ] Run `benchmark-local-api.ps1` and record actual latency metrics
- [ ] Capture screenshots following `docs/SCREENSHOT_GUIDE.md`
- [ ] Record 3-minute demo video following `docs/DEMO_SCRIPT.md`
- [ ] Choose and add a `LICENSE` file (MIT recommended for portfolio projects; awaiting owner approval)
- [ ] Review `git status`, commit, and push to GitHub
