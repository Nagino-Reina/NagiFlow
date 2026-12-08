"""What the backend says about itself."""

from importlib.metadata import version

from fastapi import APIRouter
from pydantic import BaseModel

from nagiflow.operations.nature import Nature, declared

router = APIRouter()


class About(BaseModel):
    name: str
    version: str


@router.get("/api/about", openapi_extra=declared(Nature.READS))
async def get_about() -> About:
    return About(name="NagiFlow", version=version("nagiflow"))
