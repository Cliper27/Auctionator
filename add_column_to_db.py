import sqlite3

from src.globals import db_path

table = "auction"
column = "language"


def main() -> None:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f'ALTER TABLE {table} ADD COLUMN {column} TEXT DEFAULT "en";')
    conn.commit()

    print(f"Column {column} inserted successfully into {table}")

    conn.close()


if __name__ == "__main__":
    main()
