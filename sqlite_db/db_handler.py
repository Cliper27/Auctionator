import sqlite3
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from ..auction_lib.auction_data import Auction
    from ..auction_lib.auction_types import Bid

class Database:
    conn: sqlite3.Connection

    @staticmethod
    def connect(db: str, *args, **kwargs) -> None:
        Database.conn = sqlite3.connect(db, *args, **kwargs)
        Database.conn.row_factory = sqlite3.Row

        cursor = Database.conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("PRAGMA synchronous = FULL;")
        Database.conn.commit()
        cursor.close()

    @staticmethod
    def close() -> None:
        Database.conn.close()

    # TODO: SELECT methods (methods for retrieving info from db)

    @staticmethod
    def close_auction(auction_id: int) -> None:
        Database._change_auction_state(auction_id, 'closed')

    @staticmethod
    def open_auction(auction_id: int) -> None:
        Database._change_auction_state(auction_id, 'open')

    @staticmethod
    def get_auction_id_from_message_id(message_id: int) -> int:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute("SELECT id FROM auction WHERE message_id = ? ;",
                           (message_id,))
            auction_id = cursor.fetchone()
            if auction_id is not None:
                auction_id = auction_id["id"]
            Database.conn.commit()
            cursor.close()
            return auction_id
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor: cursor.close()
            print(f"Error retrieving auction id from message id {message_id}: {e}")


    @staticmethod
    def get_auctions_in_server(server_id: int) -> list:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute("SELECT id, url FROM message WHERE server_id = ? ;",
                           (server_id,))
            if not (messages := cursor.fetchall()):
                print(f"Server {server_id} has no auctions.")
                cursor.close()
                return messages
            message_ids = [m["id"] for m in messages]
            message_urls = [m["url"] for m in messages]
            cursor.execute(f"SELECT * FROM auction WHERE message_id IN ({", ".join(["?"] * len(message_ids))});",
                           message_ids)
            auctions = [dict(row)|{"message_url": m_url} for row, m_url in zip(cursor.fetchall(), message_urls)]
            Database.conn.commit()
            cursor.close()
            return auctions
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor: cursor.close()
            print(f"Error retrieving auctions from server {server_id}: {e}")

    @staticmethod
    def delete_auction_by_message_id(message_id: int):
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute("SELECT author_id FROM auction WHERE message_id = ? ;",
                           (message_id,))

            if not (author_id := cursor.fetchone()):
                print(f"Could not delete auction. Message id {message_id} does not exist in Database.")
                cursor.close()
                return

            cursor.execute("DELETE FROM message WHERE id =  ? ;",
                           (message_id,))
            Database._delete_author(cursor, author_id["author_id"])

            Database.conn.commit()
            cursor.close()
            print("Auction deleted successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor: cursor.close()
            print(f"Error deleting auction: {e}")

    @staticmethod
    def delete_auction_by_id(auction_id: int):
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute("SELECT author_id FROM auction WHERE id = ? ;",
                           (auction_id,))
            if not (author_id := cursor.fetchone()):
                print(f"Could not delete auction. Auction id {auction_id} does not exist in Database.")
                cursor.close()
                return

            cursor.execute("""
                DELETE FROM message
                WHERE id = (
                    SELECT message_id FROM auction WHERE id = ?
                );
            """, (auction_id,))
            Database._delete_author(cursor, author_id["author_id"])

            Database.conn.commit()
            cursor.close()
            print("Auction deleted successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor: cursor.close()
            print(f"Error deleting auction: {e}")

    @staticmethod
    def insert_auction(auction: 'Auction') -> int | None:
        auction_id = None
        cursor = None
        try:
            cursor = Database.conn.cursor()
            Database._insert_into_message(cursor, auction)
            Database._insert_into_author(cursor, auction.author.id, auction.author.name)
            Database._insert_into_auction(cursor, auction)

            auction_id = cursor.lastrowid

            Database._insert_into_params(cursor, auction_id, auction)

            Database.conn.commit()
            cursor.close()
            print("Auction created successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor: cursor.close()
            print(f"Error creating auction: {e}")
        return auction_id

    @staticmethod
    def insert_bid(bid: 'Bid', auction_id: int) -> int | None:
        bid_id = None
        cursor = None
        try:
            cursor = Database.conn.cursor()
            Database._insert_into_bid(cursor, bid, auction_id)
            bid_id = cursor.lastrowid
            Database._insert_into_author(cursor, bid.author.id, bid.author.name)

            Database.conn.commit()
            cursor.close()
            print("Bid submitted successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor: cursor.close()
            print(f"Error submitting bid: {e}")
        return bid_id

    @staticmethod
    def _change_auction_state(auction_id: int, new_state: str) -> None:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute("UPDATE auction SET state = ? WHERE id = ?;",
                           (new_state, auction_id))
            Database.conn.commit()
            cursor.close()
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor: cursor.close()
            print(f"Error changing auction {auction_id} state to {new_state}: {e}")


    @staticmethod
    def _delete_author(cursor: sqlite3.Cursor, author_id: int):
        cursor.execute("SELECT 1 FROM auction WHERE author_id = ? LIMIT 1;",
                       (author_id,))
        has_other_auctions = cursor.fetchone() is not None

        cursor.execute("SELECT 1 FROM bid WHERE author_id = ? LIMIT 1;",
                       (author_id,))
        has_bids = cursor.fetchone() is not None

        if not has_other_auctions and not has_bids:
            cursor.execute("DELETE FROM author WHERE id = ?;",
                           (author_id,))
            print(f"Author {author_id} deleted successfully!")


    @staticmethod
    def _insert_into_bid(cursor: sqlite3.Cursor, bid: 'Bid', auction_id: int) -> dict:
        bid_values = {
            "author_id": bid.author.id,
            "amount": bid.amount,
            "auction_id": auction_id
        }
        cursor.execute(
            "INSERT INTO bid (author_id, amount, auction_id) "
            "VALUES (:author_id, :amount, :auction_id);",
            bid_values
        )
        return bid_values

    @staticmethod
    def _insert_into_message(cursor: sqlite3.Cursor, auction: 'Auction') -> dict:
        message_values = {
            "id": auction.message.id,
            "channel_id": auction.message.channel.id,
            "server_id": auction.message.guild.id,
            "url": auction.message_url
        }
        cursor.execute(
            "INSERT INTO message (id, channel_id, server_id, url) "
            "VALUES (:id, :channel_id, :server_id, :url);",
            message_values
        )
        return message_values

    @staticmethod
    def _insert_into_auction(cursor: sqlite3.Cursor, auction: 'Auction') -> dict:
        auction_values = {
            "message_id": auction.message.id,
            "name": auction.name,
            "state": auction.state,
            "author_id": auction.author.id,
            "type": auction.auction_type_name.lower(),
            "image_url": auction.image.url if auction.image else None,
            "url": auction.url,
            "description": auction.description
        }
        cursor.execute(
            "INSERT INTO auction (message_id, name, state, author_id, type, image_url, url, description) "
            "VALUES (:message_id, :name, :state, :author_id, :type, :image_url, :url, :description);",
            auction_values
        )
        return auction_values

    @staticmethod
    def _insert_into_params(cursor: sqlite3.Cursor, auction_id: int, auction: 'Auction') -> dict:
        param_values = {}
        if auction.auction_type_name == "english":
            param_values = {
                "auction_id": auction_id,
                "min_bid_increment": auction.auction.min_bid_increment
            }
            cursor.execute(
                "INSERT INTO english_params (auction_id, min_bid_increment) "
                "VALUES (:auction_id, :min_bid_increment);",
                param_values
            )
        elif auction.auction_type_name == "roll":
            param_values = {
                "auction_id": auction_id,
                "min_value": auction.auction.min_value,
                "max_value": auction.auction.max_value
            }
            cursor.execute(
                "INSERT INTO roll_params (auction_id, min_value, max_value) "
                "VALUES (:auction_id, :min_value, :max_value);",
                param_values
            )
        return param_values

    @staticmethod
    def _insert_into_author(cursor: sqlite3.Cursor, author_id: int, author_name: str) -> dict:
        author_values = {
            "id": author_id,
            "name": author_name
        }
        cursor.execute(
            "INSERT OR IGNORE INTO author (id, name) "
            "VALUES (:id, :name);",
            author_values
        )
        return author_values