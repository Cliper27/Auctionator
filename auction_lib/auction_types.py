import random
from dataclasses import dataclass
from typing import Final, ClassVar, Any, Optional
from datetime import datetime

from discord import Interaction

from sqlite_db import Database

@dataclass
class Bid:
    author: Interaction.user
    amount: float | int
    auction_id: int

    def __post_init__(self):
        self.timestamp: datetime = datetime.now()
        Database.insert_bid(self.author.id, self.author.name, self.amount, self.auction_id)

    def __str__(self):
        return f"{self.author.name}: {self.amount}"

class Roll:
    generic_description: ClassVar[str] = ("Each player rolls a random number from `min_value` to `max_value`. "
                                  "The highest number wins.\n"
                                  "Numbers are integers. By default, there can be several winners. "
                                  "To break a tie, all winners reroll.") # max 100 chars before '\n'
    def __init__(self, min_value: int=1, max_value: int=100):
        self.min_value = min_value
        self.max_value = max_value
        self.description: ClassVar[str] = (f"Each player rolls a random number from `{min_value}` to `{max_value}`."
                                            "\nThe highest number wins."
                                            "\nTo break a tie, all winners reroll.")

class English:
    generic_description: ClassVar[str] = ("Open ascending price auction. A minimum bidding increment can be set."
                                      "Highest bid wins.\n") # max 100 chars before '\n'
    def __init__(self, min_bid_increment: float=0.0, starting_price: float=0.0):
        self.min_bid_increment = min_bid_increment
        self.starting_price = starting_price
        self.description: ClassVar[str] = ("Open ascending price auction."
                                            f"\nMinimum bidding increment: `{min_bid_increment}`"
                                            f"\nStarting price: `{starting_price}`\n")

ALLOWED_TYPES: Final[dict[str, str]] = {'roll' : Roll.generic_description[:Roll.generic_description.index('\n')],
                                        'english': English.generic_description[:English.generic_description.index('\n')]}
