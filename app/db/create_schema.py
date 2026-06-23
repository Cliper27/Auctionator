import sqlite3


def main() -> None:
    conn = sqlite3.connect("../../auctionator.db")
    cursor = conn.cursor()

    with open("schema.sql", "r") as schema_file:
        schema_sql = schema_file.read()

    cursor.executescript(schema_sql)
    conn.commit()

    print("Database schema loaded successfully!")

    conn.close()


if __name__ == "__main__":
    main()
