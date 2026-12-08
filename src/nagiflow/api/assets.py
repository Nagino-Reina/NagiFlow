"""The routes of assets, tags, licences and of deleting for good."""

import mimetypes
from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse, StreamingResponse
from starlette.responses import Response

from nagiflow.api.working import Working
from nagiflow.operations import assets as ops
from nagiflow.operations import licences, purge
from nagiflow.operations.nature import Nature, declared
from nagiflow.operations.paging import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Page
from nagiflow.operations.records import Ids
from nagiflow.store import files

router = APIRouter()
READS = declared(Nature.READS)
CHANGES = declared(Nature.CHANGES)

PageSize = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)]

# An asset's file never changes.
FOR_GOOD = {"Cache-Control": "max-age=31536000, immutable"}

CONTENT = {
    "responses": {
        "200": {
            "description": "The file, or a ZIP archive of the folder",
            "content": {
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"}
                }
            },
        }
    }
}


@router.get("/api/assets", openapi_extra=READS)
def list_assets(
    work: Working,
    scope: ops.Scope | None = None,
    project_id: UUID | None = None,
    character_id: UUID | None = None,
    kind: ops.AssetKind | None = None,
    tag: Annotated[list[str] | None, Query()] = None,
    group_id: UUID | None = None,
    q: str | None = None,
    order_by: ops.AssetOrder = "created_at desc",
    page_size: PageSize = DEFAULT_PAGE_SIZE,
    page_token: str | None = None,
) -> Page[ops.Asset]:
    return ops.list_assets(
        work.session,
        work.store,
        scope=scope,
        project_id=project_id,
        character_id=character_id,
        kind=kind,
        tags=tag,
        group_id=group_id,
        q=q,
        order_by=order_by,
        page_size=page_size,
        page_token=page_token,
    )


@router.post("/api/assets", status_code=201, openapi_extra=CHANGES)
def create_asset(work: Working, body: ops.NewAsset) -> ops.Asset:
    return ops.create_asset(work, body)


@router.patch("/api/assets", openapi_extra=CHANGES)
def update_assets(work: Working, body: ops.AssetsUpdate) -> ops.Assets:
    with work.change("update_assets") as change:
        return ops.update_assets(change, work.store, body)


@router.post("/api/assets/delete", status_code=204, openapi_extra=CHANGES)
def delete_assets(work: Working, body: Ids) -> None:
    with work.change("delete_assets") as change:
        ops.delete_assets(change, body.ids)


@router.get("/api/assets/{id}", openapi_extra=READS)
def get_asset(work: Working, id: UUID) -> ops.Asset:
    return ops.get_asset(work.session, work.store, id)


@router.get(
    "/api/assets/{id}/content",
    response_class=Response,
    openapi_extra=READS | CONTENT,
)
def get_asset_content(work: Working, id: UUID, download: bool = False) -> Response:
    row, path = ops.content_of(work.session, work.store, id)
    if row.held_as == "folder":
        name = quote(f"{row.name}.zip")
        return StreamingResponse(
            files.zip_stream(files.files_of(path)),
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename*=utf-8''{name}"},
        )
    file_name = f"{row.name}.{row.extension}" if row.extension else row.name
    media_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
    return FileResponse(
        path,
        media_type=media_type,
        filename=file_name if download else None,
        headers=FOR_GOOD,
    )


@router.get("/api/assets/{id}/sources", openapi_extra=READS)
def list_asset_sources(work: Working, id: UUID) -> Page[ops.AssetSource]:
    return ops.list_asset_sources(work.session, work.store, id)


@router.get("/api/assets/{id}/uses", openapi_extra=READS)
def list_asset_uses(work: Working, id: UUID) -> Page[ops.AssetUse]:
    return ops.list_asset_uses(work.session, id)


@router.patch("/api/assets/{id}", openapi_extra=CHANGES)
def update_asset(work: Working, id: UUID, body: ops.AssetUpdate) -> ops.Asset:
    with work.change("update_asset") as change:
        return ops.update_asset(change, work.store, id, body)


@router.delete("/api/assets/{id}", status_code=204, openapi_extra=CHANGES)
def delete_asset(work: Working, id: UUID) -> None:
    with work.change("delete_asset") as change:
        ops.delete_asset(change, id)


@router.post("/api/assets/{id}/restore", openapi_extra=CHANGES)
def restore_asset(work: Working, id: UUID) -> ops.Asset:
    with work.change("restore_asset") as change:
        return ops.restore_asset(change, work.store, id)


@router.get("/api/model-formats", openapi_extra=READS)
def list_model_formats() -> Page[ops.ModelFormat]:
    return ops.list_model_formats()


@router.get("/api/tags", openapi_extra=READS)
def list_tags(work: Working, q: str | None = None) -> Page[ops.TagCount]:
    return ops.list_tags(work.session, q)


@router.get("/api/licences", openapi_extra=READS)
def list_licences(work: Working, q: str | None = None) -> Page[licences.Licence]:
    return licences.list_licences(work.session, q)


@router.post("/api/licences", status_code=201, openapi_extra=CHANGES)
def create_licence(work: Working, body: licences.NewLicence) -> licences.Licence:
    with work.change("create_licence") as change:
        return licences.create_licence(change, body)


@router.patch("/api/licences/{id}", openapi_extra=CHANGES)
def update_licence(
    work: Working, id: UUID, body: licences.LicenceUpdate
) -> licences.Licence:
    with work.change("update_licence") as change:
        return licences.update_licence(change, id, body)


@router.post(
    "/api/removed-items/purge", openapi_extra=declared(Nature.CANNOT_BE_UNDONE)
)
def purge_removed_items(work: Working, body: purge.PurgeRequest) -> purge.Purged:
    return purge.purge_removed_items(work, body)
