import sqlite3
import logging
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.auction_data import Auction

from ..core.types import AuctionTypes, AuctionState


logger = logging.getLogger(__name__)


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

    @staticmethod
    def close_auction(auction_id: int) -> None:
        Database._change_auction_state(auction_id, AuctionState.CLOSED.value)

    @staticmethod
    def open_auction(auction_id: int) -> None:
        Database._change_auction_state(auction_id, AuctionState.OPEN.value)

    @staticmethod
    def get_expired_auctions() -> list | None:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute(
                "SELECT * FROM auction WHERE ends_at <= ? AND ends_at IS NOT NULL AND state = 'open'",
                (datetime.now(),),
            )
            if not (expired_auctions := cursor.fetchall()):
                cursor.close()
                return []

            vals = ", ".join("?" * len(expired_auctions))
            message_ids = [au["message_id"] for au in expired_auctions]
            cursor.execute(f"SELECT * FROM message WHERE id IN ({vals}) ;", message_ids)
            if not (messages := cursor.fetchall()):
                logger.warning(
                    f"Messages {', '.join([m['id'] for m in messages])} not found."
                )
                cursor.close()
                return []

            Database.conn.commit()
            cursor.close()
            return [
                {"message": m, "auction": au}
                for m, au in zip(messages, expired_auctions)
            ]
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error retrieving expired auctions: {e}")

    @staticmethod
    def get_auctions_data_from_message_ids(message_ids) -> list | None:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            vals = ", ".join("?" * len(message_ids))
            cursor.execute(
                f"SELECT id, message_id, type, state, ends_at, language FROM auction WHERE message_id IN ({vals})",
                message_ids,
            )
            auctions = cursor.fetchall()
            Database.conn.commit()
            cursor.close()
            return auctions
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error retrieving auctions: {e}")

    @staticmethod
    def get_all_messages() -> list | None:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute("SELECT * FROM message")
            messages = cursor.fetchall()
            Database.conn.commit()
            cursor.close()
            return messages
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error retrieving messages: {e}")

    @staticmethod
    def get_author_name(author_id: int) -> str | None:
        cursor = None
        author_name = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute("SELECT name FROM author WHERE id = ? ;", (author_id,))
            author = cursor.fetchone()
            if author is not None:
                author_name = author["name"]
            Database.conn.commit()
            cursor.close()
            return author_name
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error retrieving author name from id {author_id}: {e}")

    @staticmethod
    def get_auction_by_message_id(message_id: int) -> dict | None:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute("SELECT * FROM message WHERE id = ? ;", (message_id,))
            if not (message := cursor.fetchone()):
                logger.warning(f"Message {message_id} not found.")
                cursor.close()
                return {}

            cursor.execute(
                "SELECT * FROM auction WHERE message_id = ? ;", (message_id,)
            )
            if not (auction := cursor.fetchone()):
                logger.warning(f"Auction not found for message {message_id}.")
                cursor.close()
                return {}

            cursor.execute(
                f"SELECT * FROM {auction['type']}_params WHERE auction_id = ? ;",
                (auction["id"],),
            )
            if not (auction_params := cursor.fetchone()):
                logger.warning(f"Auction params not found for auction {auction['id']}.")
                cursor.close()
                return {}

            cursor.execute("SELECT * FROM bid WHERE auction_id = ? ;", (auction["id"],))
            bids = cursor.fetchall()

            Database.conn.commit()
            cursor.close()
            return {
                "message": message,
                "auction": auction,
                f"{auction['type']}_params": auction_params,
                "bids": bids,
            }
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(
                f"Error retrieving auction data from message {message_id}: {e}"
            )

    @staticmethod
    def get_auction_id_from_message_id(message_id: int) -> int | None:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute(
                "SELECT id FROM auction WHERE message_id = ? ;", (message_id,)
            )
            auction_id = cursor.fetchone()
            if auction_id is not None:
                auction_id = auction_id["id"]
            Database.conn.commit()
            cursor.close()
            return auction_id
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(
                f"Error retrieving auction id from message id {message_id}: {e}"
            )

    @staticmethod
    def get_auctions_in_server(server_id: int) -> list | None:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute(
                "SELECT id, url FROM message WHERE server_id = ? ;", (server_id,)
            )
            if not (messages := cursor.fetchall()):
                logger.warning(f"Server {server_id} has no auctions.")
                cursor.close()
                return messages
            message_ids = [m["id"] for m in messages]
            message_urls = [m["url"] for m in messages]
            cursor.execute(
                f"SELECT * FROM auction WHERE message_id IN ({', '.join(['?'] * len(message_ids))});",
                message_ids,
            )
            auctions = [
                dict(row) | {"message_url": m_url}
                for row, m_url in zip(cursor.fetchall(), message_urls)
            ]
            Database.conn.commit()
            cursor.close()
            return auctions
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error retrieving auctions from server {server_id}: {e}")

    @staticmethod
    def delete_auction_by_message_id(message_id: int):
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute(
                "SELECT id, author_id FROM auction WHERE message_id = ? ;",
                (message_id,),
            )

            if not (data := cursor.fetchone()):
                logger.warning(
                    f"Could not delete auction. Message id {message_id} does not exist in Database."
                )
                cursor.close()
                return

            cursor.execute("DELETE FROM message WHERE id =  ? ;", (message_id,))
            Database._delete_author(cursor, data["author_id"])

            Database.conn.commit()
            cursor.close()
            logger.info(f"Auction {data['id']} deleted successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error deleting auction from message {message_id}: {e}")

    @staticmethod
    def delete_auction_by_id(auction_id: int):
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute(
                "SELECT author_id, message_id FROM auction WHERE id = ? ;",
                (auction_id,),
            )
            if not (author_and_msg_id := cursor.fetchone()):
                logger.warning(
                    f"Could not delete auction {auction_id}: id does not exist."
                )
                cursor.close()
                return

            if not author_and_msg_id["message_id"]:
                cursor.execute("DELETE FROM auction WHERE id = ?; ", (auction_id,))
                logger.warning(f"Deleted auction {auction_id} with NULL message id.")
            else:
                cursor.execute(
                    """
                    DELETE FROM message
                    WHERE id = (
                        SELECT message_id FROM auction WHERE id = ?
                    );
                """,
                    (auction_id,),
                )
            Database._delete_author(cursor, author_and_msg_id["author_id"])

            Database.conn.commit()
            cursor.close()
            logger.info(f"Auction {auction_id} deleted successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error deleting auction {auction_id}: {e}")

    @staticmethod
    def insert_end_time(auction_id: int, date: datetime | None) -> int | None:
        cursor = None
        date_ = date.strftime("%Y-%m-%d %H:%M:%S") if date else None
        try:
            cursor = Database.conn.cursor()
            cursor.execute(
                "UPDATE auction SET ends_at = ? WHERE id = ?;", (date_, auction_id)
            )
            Database.conn.commit()
            cursor.close()
            logger.info(
                f"Date {date_} inserted successfully into auction {auction_id}!"
            )
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(
                f"Error inserting date {date_} into auction {auction_id}: {e}"
            )
        return auction_id

    @staticmethod
    def insert_message(auction: "Auction") -> int | None:
        message_id = None
        cursor = None

        if auction.message is None:
            logger.error("auction.message is None in Database.insert_message")
            return

        try:
            cursor = Database.conn.cursor()
            Database._insert_into_message(cursor, auction)
            message_id = auction.message.id
            auction_id = auction.auction.auction_id

            cursor.execute(
                "UPDATE auction SET message_id = ? WHERE id = ?;",
                (message_id, auction_id),
            )

            Database.conn.commit()
            cursor.close()
            logger.info(f"Message {message_id} inserted successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error inserting message {message_id}: {e}")
        return message_id

    @staticmethod
    def insert_auction(auction: "Auction") -> int | None:
        auction_id = None
        cursor = None
        try:
            cursor = Database.conn.cursor()
            if auction.message:
                Database._insert_into_message(cursor, auction)
            Database._insert_into_author(cursor, auction.author.id, auction.author.name)
            Database._insert_into_auction(cursor, auction)

            auction_id = cursor.lastrowid

            Database._insert_into_params(cursor, auction_id, auction)

            Database.conn.commit()
            cursor.close()
            logger.info(f"Auction {auction_id} created successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error creating auction {auction_id}: {e}")
        return auction_id

    @staticmethod
    def insert_bid(
        author_id: int,
        author_name: str,
        amount: int | float,
        auction_id: int,
        tie_breaker: int = 0,
    ) -> int | None:
        bid_id = None
        cursor = None
        try:
            cursor = Database.conn.cursor()
            Database._insert_into_bid(
                cursor, author_id, amount, auction_id, tie_breaker
            )
            bid_id = cursor.lastrowid
            Database._insert_into_author(cursor, author_id, author_name)

            Database.conn.commit()
            cursor.close()
            logger.info(f"Bid {bid_id} submitted successfully!")
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(f"Error submitting bid {bid_id}: {e}")
        return bid_id

    @staticmethod
    def _change_auction_state(auction_id: int, new_state: str) -> None:
        cursor = None
        try:
            cursor = Database.conn.cursor()
            cursor.execute(
                "UPDATE auction SET state = ? WHERE id = ?;", (new_state, auction_id)
            )
            Database.conn.commit()
            cursor.close()
        except sqlite3.Error as e:
            Database.conn.rollback()
            if cursor:
                cursor.close()
            logger.exception(
                f"Error changing auction {auction_id} state to {new_state}: {e}"
            )

    @staticmethod
    def _delete_author(cursor: sqlite3.Cursor, author_id: int):
        cursor.execute(
            "SELECT 1 FROM auction WHERE author_id = ? LIMIT 1;", (author_id,)
        )
        has_other_auctions = cursor.fetchone() is not None

        cursor.execute("SELECT 1 FROM bid WHERE author_id = ? LIMIT 1;", (author_id,))
        has_bids = cursor.fetchone() is not None

        if not has_other_auctions and not has_bids:
            cursor.execute("DELETE FROM author WHERE id = ?;", (author_id,))
            logger.info(f"Author {author_id} deleted successfully!")

    @staticmethod
    def _insert_into_bid(
        cursor: sqlite3.Cursor,
        author_id: int,
        amount: float | int,
        auction_id: int,
        tie_breaker: int = 0,
    ) -> dict:
        bid_values = {
            "author_id": author_id,
            "amount": amount,
            "auction_id": auction_id,
            "tie_breaker": tie_breaker,
        }
        cursor.execute(
            "INSERT INTO bid (author_id, amount, auction_id, tie_breaker) "
            "VALUES (:author_id, :amount, :auction_id, :tie_breaker);",
            bid_values,
        )
        return bid_values

    @staticmethod
    def _insert_into_message(cursor: sqlite3.Cursor, auction: "Auction") -> dict:
        if auction.message is None:
            logger.error("auction.message is None in Database._insert_into_message")
            return {}

        if auction.message.guild is None:
            logger.error(
                "auction.message.guild is None in Database._insert_into_message"
            )
            return {}

        message_values = {
            "id": auction.message.id,
            "channel_id": auction.message.channel.id,
            "server_id": auction.message.guild.id,
            "url": auction.message_url,
        }
        cursor.execute(
            "INSERT INTO message (id, channel_id, server_id, url) "
            "VALUES (:id, :channel_id, :server_id, :url);",
            message_values,
        )
        return message_values

    @staticmethod
    def _insert_into_auction(cursor: sqlite3.Cursor, auction: "Auction") -> dict:
        auction_values = {
            "message_id": auction.message.id if auction.message else None,
            "name": auction.name,
            "state": auction.state.value,
            "language": auction.language.value,
            "author_id": auction.author.id,
            "type": auction.auction_type_name.lower(),
            "image_url": auction.image.url if auction.image else None,
            "url": auction.url,
            "description": auction.description,
        }
        cursor.execute(
            "INSERT INTO auction (message_id, name, state, language, author_id, type, image_url, url, description) "
            "VALUES (:message_id, :name, :state, :language, :author_id, :type, :image_url, :url, :description);",
            auction_values,
        )
        return auction_values

    @staticmethod
    def _insert_into_params(
        cursor: sqlite3.Cursor, auction_id: int | None, auction: "Auction"
    ) -> dict:
        param_values = {}
        if auction.auction_type_name == AuctionTypes.ENGLISH.value:
            param_values = {
                "auction_id": auction_id,
                "min_bid_increment": auction.auction.min_bid_increment,  # pyright: ignore[reportAttributeAccessIssue]
                "starting_price": auction.auction.starting_price,  # pyright: ignore[reportAttributeAccessIssue]
            }
            cursor.execute(
                "INSERT INTO english_params (auction_id, min_bid_increment, starting_price) "
                "VALUES (:auction_id, :min_bid_increment, :starting_price);",
                param_values,
            )
        elif auction.auction_type_name == AuctionTypes.ROLL.value:
            param_values = {
                "auction_id": auction_id,
                "min_value": auction.auction.min_value,  # pyright: ignore[reportAttributeAccessIssue]
                "max_value": auction.auction.max_value,  # pyright: ignore[reportAttributeAccessIssue]
            }
            cursor.execute(
                "INSERT INTO roll_params (auction_id, min_value, max_value) "
                "VALUES (:auction_id, :min_value, :max_value);",
                param_values,
            )
        return param_values

    @staticmethod
    def _insert_into_author(
        cursor: sqlite3.Cursor, author_id: int, author_name: str
    ) -> dict:
        author_values = {"id": author_id, "name": author_name}
        cursor.execute(
            "INSERT OR IGNORE INTO author (id, name) VALUES (:id, :name);",
            author_values,
        )
        return author_values
