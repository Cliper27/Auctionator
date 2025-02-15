import sqlite3

conn = sqlite3.connect("../auctionator.db")
cursor = conn.cursor()

with open("schema.sql", "r") as schema_file:
    schema_sql = schema_file.read()

# Execute schema SQL
cursor.executescript(schema_sql)
conn.commit()

print("Database schema loaded successfully!")

# Close the connection
conn.close()