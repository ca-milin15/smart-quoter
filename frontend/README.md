# SmartQuoter frontend

The Next.js client connects to the local FastAPI backend. From the repository root, start the backend services:

```powershell
.\backend\scripts\start-local.ps1
.\backend\scripts\check-health.ps1
```

Then start the frontend:

```powershell
Set-Location frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Open `http://localhost:3000`. `NEXT_PUBLIC_API_BASE_URL` defaults to `http://127.0.0.1:8000`; set it in `.env.local` if the API uses another address. The browser calls `GET /health`, `POST /quotes`, and `POST /quotes/{quote_id}/feedback` directly. Local API CORS allows the `localhost:3000` and `127.0.0.1:3000` origins.

The local backend workflow uses local HTTP invocation and local state/report storage. Real proposal generation still requires `HF_TOKEN` to be set before starting the backend. Stop backend services with `.\backend\scripts\stop-local.ps1`.
