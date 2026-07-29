from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from supabase_client import PORT, supabase

security = HTTPBearer(auto_error=False)

app = FastAPI(
    title="Auth API",
    description="Secure API with Supabase Auth — signup, login, logout, and protected routes.",
    version="1.0",
)


@app.on_event("startup")
def on_startup():
    assert supabase is not None
    print("Server running and connected to Supabase")


class AuthError(Exception):
    def __init__(self, status_code: int, error: str):
        self.status_code = status_code
        self.error = error


@app.exception_handler(AuthError)
async def auth_error_handler(_request: Request, exc: AuthError):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.error})


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> dict:
    """Reusable auth dependency — verifies Bearer JWT via Supabase."""
    if credentials is None or not credentials.credentials:
        raise AuthError(401, "Access token required")

    token = credentials.credentials
    try:
        result = supabase.auth.get_user(token)
    except Exception:
        raise AuthError(401, "Invalid or expired token") from None

    user = result.user
    if user is None:
        raise AuthError(401, "Invalid or expired token")

    return {
        "id": user.id,
        "email": user.email,
        "created_at": str(user.created_at) if user.created_at else None,
        "token": token,
    }


@app.get("/", summary="API info")
def root():
    return {
        "name": "Auth API",
        "version": "1.0",
        "endpoints": [
            "/auth/signup",
            "/auth/login",
            "/auth/logout",
            "/protected/profile",
            "/protected/dashboard",
            "/public/info",
        ],
    }


@app.post("/auth/signup", status_code=201, summary="Create an account")
async def signup(request: Request):
    """Register a new user with email and password via Supabase Auth."""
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
        result = supabase.auth.sign_up({"email": email.strip(), "password": password})
    except Exception as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})

    if result.user is None:
        return JSONResponse(status_code=400, content={"error": "Signup failed"})

    return {
        "user": {
            "id": result.user.id,
            "email": result.user.email,
            "created_at": str(result.user.created_at) if result.user.created_at else None,
        }
    }


@app.post("/auth/login", summary="Log in and get a JWT")
async def login(request: Request):
    """Authenticate and return access_token + refresh_token."""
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
    except Exception as exc:
        message = str(exc)
        if "Email not confirmed" in message:
            return JSONResponse(
                status_code=401,
                content={
                    "error": "Email not confirmed. In Supabase: Authentication → Providers → Email → turn OFF Confirm email"
                },
            )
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


@app.post("/auth/logout", status_code=204, summary="Log out")
def logout(user: Annotated[dict, Depends(get_current_user)]):
    """Invalidate the current session. Requires a valid Bearer token."""
    try:
        supabase.auth.sign_out()
    except Exception:
        pass
    return Response(status_code=204)


@app.get("/public/info", summary="Public info (no auth)")
def public_info():
    """Anyone can call this — no token needed."""
    return {"message": "Welcome stranger! This info is public."}


@app.get("/protected/profile", summary="Get current user profile")
def protected_profile(user: Annotated[dict, Depends(get_current_user)]):
    """Returns the authenticated user's id, email, and created_at."""
    return {
        "id": user["id"],
        "email": user["email"],
        "created_at": user["created_at"],
    }


@app.get("/protected/dashboard", summary="Protected dashboard")
def protected_dashboard(user: Annotated[dict, Depends(get_current_user)]):
    """Second protected route — proves the auth dependency is reusable."""
    return {
        "message": f"Welcome to your dashboard, {user['email']}",
        "user_id": user["id"],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=True)
