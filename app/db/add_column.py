import sqlite3

table = "auction"
column = "ends_at"


def main() -> None:
    conn = sqlite3.connect("../../auctionator.db")
    cursor = conn.cursor()
    cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} TIMESTAMP DEFAULT NULL;")
    conn.commit()

    print(f"Column {column} inserted successfully into {table}")

    conn.close()


if __name__ == "__main__":
    main()
