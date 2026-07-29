# Auth API

A secure FastAPI backend that uses **Supabase Auth** as the identity provider. Clients sign up / log in, receive a JWT, and present it as `Authorization: Bearer <token>` to open protected routes.

## Quick start

1. Create a free project at [supabase.com](https://supabase.com) (e.g. name it `Auth-Practice`).
2. Copy your **Project URL** and **anon/public key** from **Project Settings → API**.
3. Configure env and run:

```bash
cp .env.example .env
# edit .env with your SUPABASE_URL and SUPABASE_KEY

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs (click **Authorize**, paste your JWT)

You should see `Server running and connected to Supabase` in the terminal.

## Auth flow

1. Client calls `POST /auth/signup` or `POST /auth/login` with email + password.
2. Supabase returns a JWT (`access_token`).
3. Client sends that JWT in `Authorization: Bearer <token>` to protected routes.
4. The FastAPI dependency `get_current_user` verifies the token with `supabase.auth.get_user(token)`.

## Endpoints

| Method | Path | Auth? | Success | Errors |
|--------|------|-------|---------|--------|
| `POST` | `/auth/signup` | No | `201` | `400` |
| `POST` | `/auth/login` | No | `200` (+ JWT) | `400`, `401` |
| `POST` | `/auth/logout` | Bearer | `204` | `401` |
| `GET` | `/public/info` | No | `200` | — |
| `GET` | `/protected/profile` | Bearer | `200` | `401` |
| `GET` | `/protected/dashboard` | Bearer | `200` | `401` |

## Example curl flow

```bash
# Sign up
curl -i -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# Log in (copy access_token from the response)
curl -i -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# Public route (no token)
curl -i http://localhost:8000/public/info

# Protected profile (paste token)
curl -i http://localhost:8000/protected/profile \
  -H "Authorization: Bearer PASTE_TOKEN_HERE"

# Missing token → 401
curl -i http://localhost:8000/protected/profile

# Logout
curl -i -X POST http://localhost:8000/auth/logout \
  -H "Authorization: Bearer PASTE_TOKEN_HERE"
```

## Swagger UI

![Swagger UI](docs/swagger-ui.png)

Protected routes show a lock icon. Use **Authorize** with your access token, then **Try it out**.

## Environment variables

| Variable | Description |
|----------|-------------|
| `SUPABASE_URL` | Project URL from Supabase dashboard |
| `SUPABASE_KEY` | Anon/public API key |
| `PORT` | Server port (default `8000`) |

**Never commit `.env`.** It is gitignored. Only `.env.example` is in the repo.

## Project layout

```text
.
├── main.py              # Routes + auth dependency
├── supabase_client.py   # Supabase client from .env
├── requirements.txt
├── .env.example
├── README.md
├── docs/swagger-ui.png
└── ai-version/          # Stage 7 quarantine copy
```

## AI vs me

### Prompt used

```text
Build a Python FastAPI Auth API using Supabase Auth.
Routes: POST /auth/signup (201), POST /auth/login (200 + JWT),
POST /auth/logout (204), GET /public/info (200), GET /protected/profile (200).
Validate missing email/password with 400. Invalid login or missing/invalid
Bearer token with 401 and {"error":"..."}. Verify JWT with supabase.auth.get_user.
Extract auth into a reusable FastAPI dependency. Enable Swagger Authorize (HTTPBearer).
```

### Comparison

- **Bearer prefix:** My dependency uses FastAPI `HTTPBearer`, which strips `Bearer ` safely. The AI version often split the header manually and could crash on `None`.
- **Invalid tokens:** Both reject bad tokens with `401`. The AI sometimes returned FastAPI’s default `{"detail":...}` instead of `{"error":...}`.
- **Prompt gaps:** I did not specify the exact public-info message string; the AI invented its own wording. Seed email confirmation settings on Supabase also matter and were not in the prompt.

## Security note

Never share your Supabase service role key. This API only needs the **anon** key. Keep `.env` local.
