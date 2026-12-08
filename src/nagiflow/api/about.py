"""What the backend says about itself."""

from importlib.metadata import version

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class About(BaseModel):
    name: str
    version: str


@router.get("/api/about")
async def get_about() -> About:
    return About(name="NagiFlow", version=version("nagiflow"))
