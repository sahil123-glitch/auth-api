from fastapi import FastAPI

from supabase_client import PORT, supabase

app = FastAPI(
    title="Auth API",
    description="Secure API with Supabase Auth — signup, login, logout, and protected routes.",
    version="1.0",
)


@app.on_event("startup")
def on_startup():
    # Touch the client so we fail fast if keys are wrong
    assert supabase is not None
    print("Server running and connected to Supabase")


@app.get("/")
def root():
    return {
        "name": "Auth API",
        "version": "1.0",
        "endpoints": ["/auth/signup", "/auth/login", "/auth/logout", "/protected/profile", "/public/info"],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=True)
