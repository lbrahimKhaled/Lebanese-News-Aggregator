import os
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from jose import jwt
from lna_db.core.types import Language
from lna_db.models.news import User

from lna_app.schema.schema import UserPreferences

router = APIRouter()


async def get_user_from_request(request: Request) -> User:
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid token")

    token = auth.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, os.getenv("SECRET_KEY", ""), algorithms=["HS256"])
        google_id = payload["sub"]
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = await User.find_one(User.google_id == google_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/me")
async def get_current_user_from_token(request: Request) -> User:
    return await get_user_from_request(request)


@router.post("/update-preferences", response_model=UserPreferences)
async def update_user_preferences(request: Request) -> UserPreferences:
    user = await get_user_from_request(request)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        body = await request.json()
        language = body.get("language")
        source_ids = body.get("source_ids", [])
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    # Optional: validate UUIDs

    valid_ids = []
    for sid in source_ids:
        try:
            valid_ids.append(UUID(sid))
        except Exception:
            continue
    user.preferences.source_ids = valid_ids

    if language:
        try:
            user.preferences.language = Language(language)
        except ValueError:
            user.preferences.language = Language("unknown")
    assert isinstance(user, User)
    await user.save()

    from lna_app.schema.schema import UserPreferences as SchemaUserPreferences

    # Convert the Beanie document to a dict and then to the Pydantic model
    return SchemaUserPreferences(
        source_ids=user.preferences.source_ids,
        language=user.preferences.language,
    )
