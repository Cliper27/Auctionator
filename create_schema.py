import sqlite3
from pathlib import Path

from app.globals import db_path


def main() -> None:
    schema_filepath = Path(__file__).parent / "app" / "db" / "schema.sql"
    if not schema_filepath.is_file():
        schema_filepath = Path("schema.sql")
        if not schema_filepath.is_file():
            raise FileNotFoundError("`schema.sql` file not found.")

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    with open(schema_filepath, "r") as schema_file:
        schema_sql = schema_file.read()

    cursor.executescript(schema_sql)
    conn.commit()

    print("Database schema loaded successfully!")

    conn.close()


if __name__ == "__main__":
    main()
