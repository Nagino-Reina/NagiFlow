"""Write the draft of a migration by comparing the tables with a database
at the newest revision. The draft is corrected by hand before it is used.

Usage: python -m nagiflow.store.revise "what changes"
"""

import sys
import tempfile
from pathlib import Path

from alembic import command
from alembic.script import ScriptDirectory

from nagiflow.store.database import create_database_engine
from nagiflow.store.migrate import alembic_config


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    count = len(list(ScriptDirectory.from_config(alembic_config()).walk_revisions()))
    with tempfile.TemporaryDirectory() as folder:
        engine = create_database_engine(
            Path(folder) / "draft.db", foreign_keys=False, pooled=False
        )
        try:
            with engine.connect() as connection:
                config = alembic_config(connection)
                command.upgrade(config, "head")
                connection.commit()
                command.revision(
                    config, sys.argv[1], autogenerate=True, rev_id=f"{count + 1:04d}"
                )
        finally:
            engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
