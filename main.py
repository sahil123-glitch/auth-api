from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from supabase_client import PORT, supabase

app = FastAPI(
    title="Auth API",
    description="Secure API with Supabase Auth — signup, login, logout, and protected routes.",
    version="1.0",
)


@app.on_event("startup")
def on_startup():
    assert supabase is not None
    print("Server running and connected to Supabase")


@app.get("/")
def root():
    return {
        "name": "Auth API",
        "version": "1.0",
        "endpoints": [
            "/auth/signup",
            "/auth/login",
            "/auth/logout",
            "/protected/profile",
            "/public/info",
        ],
    }


@app.post("/auth/signup", status_code=201)
async def signup(request: Request):
    try:
        body = await request.json()
    except Exception:
        body = {}

    email = body.get("email") if isinstance(body, dict) else None
    password = body.get("password") if isinstance(body, dict) else None

    if not isinstance(email, str) or not email.strip():
        return JSONResponse(status_code=400, content={"error": "email is required"})
    if not isinstance(password, str) or not password:
        return JSONResponse(status_code=400, content={"error": "password is required"})

    result = supabase.auth.sign_up({"email": email.strip(), "password": password})
    if result.user is None:
        return JSONResponse(status_code=400, content={"error": "Signup failed"})

    return {
        "user": {
            "id": result.user.id,
            "email": result.user.email,
            "created_at": str(result.user.created_at) if result.user.created_at else None,
        }
    }


@app.post("/auth/login")
async def login(request: Request):
    try:
        body = await request.json()
    except Exception:
        body = {}

    email = body.get("email") if isinstance(body, dict) else None
    password = body.get("password") if isinstance(body, dict) else None

    if not isinstance(email, str) or not email.strip():
        return JSONResponse(status_code=400, content={"error": "email is required"})
    if not isinstance(password, str) or not password:
        return JSONResponse(status_code=400, content={"error": "password is required"})

    try:
        result = supabase.auth.sign_in_with_password(
            {"email": email.strip(), "password": password}
        )
    except Exception:
        return JSONResponse(
            status_code=401, content={"error": "Invalid login credentials"}
        )

    if result.session is None:
        return JSONResponse(
            status_code=401, content={"error": "Invalid login credentials"}
        )

    return {
        "access_token": result.session.access_token,
        "refresh_token": result.session.refresh_token,
        "token_type": "bearer",
        "expires_in": result.session.expires_in,
        "user": {
            "id": result.user.id if result.user else None,
            "email": result.user.email if result.user else None,
        },
    }


@app.get("/public/info")
def public_info():
    return {"message": "Welcome stranger! This info is public."}


@app.get("/protected/profile")
def protected_profile(request: Request):
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer ") or not auth[7:].strip():
        return JSONResponse(
            status_code=401, content={"error": "Access token required"}
        )

    token = auth[7:].strip()
    try:
        result = supabase.auth.get_user(token)
    except Exception:
        return JSONResponse(
            status_code=401, content={"error": "Invalid or expired token"}
        )

    user = result.user
    if user is None:
        return JSONResponse(
            status_code=401, content={"error": "Invalid or expired token"}
        )

    return {
        "id": user.id,
        "email": user.email,
        "created_at": str(user.created_at) if user.created_at else None,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=True)
