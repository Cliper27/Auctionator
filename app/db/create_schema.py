import sqlite3
from pathlib import Path


def main() -> None:
    schema_filepath = Path(__file__).parent / "schema.sql"
    if not schema_filepath.is_file():
        schema_filepath = Path("schema.sql")
        if not schema_filepath.is_file():
            raise FileNotFoundError("`schema.sql` file not found.")

    conn = sqlite3.connect("../../auctionator.db")
    cursor = conn.cursor()

    with open(schema_filepath, "r") as schema_file:
        schema_sql = schema_file.read()

    cursor.executescript(schema_sql)
    conn.commit()

    print("Database schema loaded successfully!")

    conn.close()


if __name__ == "__main__":
    main()
