from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from starlette.testclient import TestClient

from nagiflow.api.app import create_app


@pytest.fixture
def data_folder(tmp_path: Path) -> Path:
    return tmp_path / "data"


@pytest.fixture
def app(data_folder: Path) -> FastAPI:
    return create_app(interface_folder=None, data_folder=data_folder)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """The application started on a data folder of its own; the database is
    open for as long as the test runs."""
    with TestClient(app, base_url="http://127.0.0.1") as started:
        yield started
