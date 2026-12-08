"""What the backend does by itself: clearing what an interruption left when
it starts, and deleting what has waited long enough."""

import logging
import os
import time
from datetime import timedelta

from sqlalchemy import select

from nagiflow.operations.purge import purge, removed_before
from nagiflow.operations.settings import removal_period
from nagiflow.operations.work import Notices, Work
from nagiflow.store import files, tables
from nagiflow.store.base import now
from nagiflow.store.startup import Store

logger = logging.getLogger(__name__)

UPLOAD_KEPT = timedelta(days=1)
CHECK_EVERY = timedelta(hours=1)


def clear_leftovers(store: Store) -> None:
    """Run at a start, before any request: the uploads of the earlier run
    go, the files of assets deleted for good go, and a file that no record
    refers to is set aside."""
    for path in store.uploads.iterdir():
        files.delete(path)
    store.received.clear()

    with Work(store) as work:
        recorded = dict(
            work.session.execute(
                select(tables.Asset.path, tables.Asset.purged_at).where(
                    tables.Asset.path.is_not(None)
                )
            ).all()
        )
    present = set()
    for month in store.assets.iterdir():
        if not month.is_dir():
            continue
        for path in month.iterdir():
            location = f"assets/{month.name}/{path.name}"
            if location not in recorded:
                target = store.unclaimed / path.name
                while target.exists():
                    target = target.with_name(f"{target.name}-again")
                files.move(path, target)
                # The time it was set aside, which its period counts from.
                os.utime(target)
                logger.warning(
                    "%s belongs to no asset and was moved to %s", location, target
                )
            elif recorded[location] is not None:
                files.delete(path)
            else:
                present.add(location)
    for location, purged_at in recorded.items():
        if purged_at is None and location not in present:
            logger.warning("The file of an asset is missing: %s", location)


def older_than(path: os.PathLike[str], age: timedelta) -> bool:
    return time.time() - os.stat(path).st_mtime > age.total_seconds()


def run_checks(store: Store, notices: Notices | None = None) -> None:
    """Run at a start and at intervals after it."""
    for path in store.uploads.iterdir():
        if older_than(path, UPLOAD_KEPT):
            files.delete(path)
            for id in [id for id in store.received if str(id) == path.name]:
                del store.received[id]
    with Work(store, notices, origin="backend") as work:
        period = removal_period(work.session)
        if period is None:
            return
        items = removed_before(work.session, now() - period)
        work.session.rollback()
        if items:
            purge(work, items)
            logger.info("Deleted %d removed items whose period ended", len(items))
    for path in store.unclaimed.iterdir():
        if older_than(path, period):
            files.delete(path)
