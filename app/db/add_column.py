import sqlite3
from pathlib import Path

table = "auction"
column = "language"


def main() -> None:
    conn = sqlite3.connect(Path(__name__).parent.parent.parent / "auctionator.db")
    cursor = conn.cursor()
    cursor.execute(f'ALTER TABLE {table} ADD COLUMN {column} TEXT DEFAULT "en";')
    conn.commit()

    print(f"Column {column} inserted successfully into {table}")

    conn.close()


if __name__ == "__main__":
    main()
