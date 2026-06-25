from dataclasses import dataclass
from datetime import datetime

from discord import User, Member

from ..db import Database


@dataclass
class Bid:
    author: User | Member
    amount: float | int
    auction_id: int

    def __post_init__(self):
        self.timestamp: datetime = datetime.now()
        Database.insert_bid(
            self.author.id, self.author.name, self.amount, self.auction_id
        )

    def __str__(self):
        return f"{self.author.name}: {self.amount}"
