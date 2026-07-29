"""
AI-generated Auth API (quarantined for Stage 7 comparison).
Typical first-pass AI output — differs in error shapes and Bearer parsing.
"""

import os
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, EmailStr
from supabase import create_client

url = os.environ["SUPABASE_URL"]
key = os.environ["SUPABASE_KEY"]
supabase = create_client(url, key)

app = FastAPI(title="Auth API (AI)")


class AuthBody(BaseModel):
    email: EmailStr
    password: str


def verify_token(authorization: str = Header(None)):
    # Manual Bearer parsing — fragile if header is missing
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = authorization.split(" ")[1]
    try:
        user = supabase.auth.get_user(token)
        if not user.user:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user.user
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")


@app.post("/auth/signup", status_code=201)
def signup(body: AuthBody):
    res = supabase.auth.sign_up({"email": body.email, "password": body.password})
    return res.user


@app.post("/auth/login")
def login(body: AuthBody):
    res = supabase.auth.sign_in_with_password(
        {"email": body.email, "password": body.password}
    )
    return {"access_token": res.session.access_token}


@app.post("/auth/logout")
def logout(user=Depends(verify_token)):
    supabase.auth.sign_out()
    return {"ok": True}  # wrong: should be 204 empty


@app.get("/public/info")
def public_info():
    return {"info": "public"}


@app.get("/protected/profile")
def profile(user=Depends(verify_token)):
    return {"id": user.id, "email": user.email}
