
import sqlite3

from app.db.database import DATABASE_URL

EXPECTED_COLUMNS = {
    "approval_status": """
        ALTER TABLE workflow_runs
        ADD COLUMN approval_status VARCHAR(20)
        NOT NULL DEFAULT 'pending'
    """,
    "approved_patch_hash": """
        ALTER TABLE workflow_runs
        ADD COLUMN approved_patch_hash VARCHAR(64)
    """,
    "pull_request_url": """
        ALTER TABLE workflow_runs
        ADD COLUMN pull_request_url VARCHAR(500)
    """,
}


def main() -> None:
    prefix = "sqlite:///"
    if not DATABASE_URL.startswith(prefix):
        raise RuntimeError(
            "This migration script supports SQLite only."
        )

    database_path = DATABASE_URL[len(prefix):]
    if database_path == ":memory:":
        raise RuntimeError(
            "In-memory SQLite databases cannot be migrated this way."
        )

    connection = sqlite3.connect(database_path)

    try:
        existing_columns = {
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(workflow_runs)"
            ).fetchall()
        }

        if not existing_columns:
            raise RuntimeError(
                "workflow_runs table was not found. "
                "Check your DATABASE_URL."
            )

        for column_name, statement in EXPECTED_COLUMNS.items():
            if column_name not in existing_columns:
                connection.execute(statement)
                print(f"Added column: {column_name}")
            else:
                print(f"Already exists: {column_name}")

        connection.commit()
        print("Day 13 database migration completed.")

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
