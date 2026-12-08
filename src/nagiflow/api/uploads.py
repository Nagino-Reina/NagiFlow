"""The routes of uploads: files on their way to becoming assets."""

import errno
from uuid import UUID, uuid7

from fastapi import APIRouter, Request
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from nagiflow.api.problems import ProblemError
from nagiflow.operations.assets import upload_not_found
from nagiflow.operations.nature import Nature, declared
from nagiflow.store import files
from nagiflow.store.startup import Store

router = APIRouter()

# Written to disk in pieces of this size, each in a worker thread, so that
# neither the event loop waits for the disk nor every small piece of the
# network changes threads.
WRITE_BYTES = 4 * 1024 * 1024

BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "application/octet-stream": {
                "schema": {"type": "string", "format": "binary"}
            }
        },
    }
}


class Upload(BaseModel):
    id: UUID
    size: int
    sha256: str


def no_room(detail: str) -> ProblemError:
    return ProblemError(
        507, "insufficient_storage", "The disk of the data folder is full", detail
    )


def store_of(request: Request) -> Store:
    store: Store | None = request.app.state.store
    if store is None:
        raise RuntimeError("the application was created without a data folder")
    return store


@router.post(
    "/api/uploads",
    status_code=201,
    openapi_extra=declared(Nature.CHANGES) | BODY,
)
async def create_upload(request: Request) -> Upload:
    store = store_of(request)
    stated = request.headers.get("content-length")
    if stated is not None and stated.isdigit():
        free = await run_in_threadpool(files.free_space, store.uploads)
        if int(stated) > free:
            raise no_room(f"The file is {stated} bytes and {free} are free")

    id = uuid7()
    receiving = files.Receiving(store.uploads / str(id))
    waiting: list[bytes] = []
    held = 0

    def write() -> None:
        for piece in waiting:
            receiving.write(piece)

    try:
        async for chunk in request.stream():
            waiting.append(chunk)
            held += len(chunk)
            if held >= WRITE_BYTES:
                await run_in_threadpool(write)
                waiting.clear()
                held = 0
        await run_in_threadpool(write)
        sha256 = await run_in_threadpool(receiving.finish)
    except OSError as error:
        receiving.give_up()
        if error.errno == errno.ENOSPC:
            raise no_room("The disk filled up while the file was written") from error
        raise
    except BaseException:
        receiving.give_up()
        raise
    store.received[id] = files.Upload(id, receiving.size, sha256)
    return Upload(id=id, size=receiving.size, sha256=sha256)


@router.delete(
    "/api/uploads/{id}", status_code=204, openapi_extra=declared(Nature.CHANGES)
)
def delete_upload(request: Request, id: UUID) -> None:
    store = store_of(request)
    if store.received.pop(id, None) is None:
        raise upload_not_found(id)
    files.delete(store.uploads / str(id))
