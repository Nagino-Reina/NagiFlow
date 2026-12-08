"""What a route that uses the database is given."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request

from nagiflow.operations.work import Work


def get_work(request: Request) -> Iterator[Work]:
    store = request.app.state.store
    if store is None:
        raise RuntimeError("the application was created without a data folder")
    with Work(store, request.app.state.event_sender, origin="screen") as work:
        yield work


Working = Annotated[Work, Depends(get_work)]
