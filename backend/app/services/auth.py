from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
from app.services.mongo import mongo

password_hash = PasswordHash.recommended()
bearer = HTTPBearer()

async def register(email, password, name):
    email = email.lower().strip()
    if await mongo.users().find_one({"email": email}):
        raise HTTPException(409, "Email already registered")
    doc = {"email": email, "name": name, "password_hash": password_hash.hash(password), "created_at": datetime.now(timezone.utc)}
    result = await mongo.users().insert_one(doc)
    return str(result.inserted_id)

async def login(email, password):
    user = await mongo.users().find_one({"email": email.lower().strip()})
    if not user or not password_hash.verify(password, user["password_hash"]):
        raise HTTPException(401, "Invalid email or password")
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    token = jwt.encode({"sub": str(user["_id"]), "email": user["email"], "name": user.get("name", ""), "exp": exp}, settings.jwt_secret, algorithm="HS256")
    return token

async def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
    except Exception:
        raise HTTPException(401, "Invalid or expired token")
    user = await mongo.users().find_one({"email": payload["email"]})
    if not user:
        raise HTTPException(401, "User not found")
    return {"id": str(user["_id"]), "email": user["email"], "name": user.get("name", "")}
