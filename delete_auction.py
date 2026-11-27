import argparse
import sys
from collections.abc import Callable

from src.db.db_handler import Database
from src.globals import db_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Manually delete an auction")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--message", "-m", type=str, help="Message ID")
    group.add_argument("--auction", "-a", type=str, help="Auction ID")
    args = parser.parse_args()

    if args.message:
        try:
            id_ = int(args.message)
        except ValueError:
            raise ValueError(
                f"ID must be an integer, but '{args.message}' was provided."
            )
        func: Callable[[int], None] = Database.delete_auction_by_message_id
    elif args.auction:
        try:
            id_ = int(args.auction)
        except ValueError:
            raise ValueError(
                f"ID must be an integer, but '{args.auction}' was provided."
            )
        func = Database.delete_auction_by_id
    else:
        sys.exit(1)

    func(id_)


if __name__ == "__main__":
    try:
        Database.connect(str(db_path), check_same_thread=False)
        main()
    finally:
        Database.close()
