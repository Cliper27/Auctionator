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

class Bids(list):
    def __init__(self, *args):
        super().__init__(*args)

    @property
    def amounts(self):
        return list(map(lambda x: x.amount, self))

    @property
    def authors(self):
        return list(map(lambda x: x.author.name, self))

    def get_highest_bids(self):
        highest_amount = max(self.amounts)
        highest_bids = Bids([b for b in self if b.amount == highest_amount])
        return highest_bids

    def __str__(self):
        return "\n".join([b.__str__() for b in self])

class GenericAuction:
    def __init__(self):
        self.auction_id = None
        self.bids = Bids()
        self.winning_bids = Bids()

    def bid(self, author: Interaction.user, amount: Any):
        raise NotImplementedError

    def break_tie(self) -> tuple[Bids[Bid], Bids[Bid]]:
        raise NotImplementedError

    # def break_tie_recursive(self) -> Bids[Bid]:
    #     raise NotImplementedError

    def get_winning_bids(self, bids_: Bids[Bid]) -> Bids[Bid]:
        self.winning_bids = bids_.get_highest_bids()
        return self.winning_bids

@dataclass
class Roll(GenericAuction):
    description: ClassVar[str] = ("Each player rolls a random number from `min_value` to `max_value`. "
                                  "The highest number wins.\n"
                                  "Numbers are integers. By default, there can be several winners. "
                                  "To break a tie, all winners reroll.") # max 100 chars before '\n'
    min_value: int=1
    max_value: int=100

    def __post_init__(self):
        super().__init__()

    def bid(self, author: Interaction.user, amount: Any=None) -> Bid:
        b = Bid(author=author, amount=random.randint(self.min_value, self.max_value), auction_id=self.auction_id)
        self.bids.append(b)
        return b

    def break_tie(self) -> tuple[Bids[Bid], Bids[Bid]]:
        if len(self.winning_bids) < 2:
            return self.winning_bids, self.bids
        new_bids_ = Bids([self.bid(author=b.author) for b in self.winning_bids])
        self.get_winning_bids(new_bids_)
        return self.winning_bids, new_bids_


@dataclass
class English(GenericAuction):
    description: ClassVar[str] = ("Open ascending price auction. A minimum bidding increment can be set."
                                  "The highest bid wins.\n") # max 100 chars before '\n'
    min_bid_increment: float=0.0
    starting_price: float=0.0

    def __post_init__(self):
        super().__init__()
        self.winner: Optional[Bid] = None

    def bid(self, author: Interaction.user, amount: int | float) -> Optional[Bid]:
        if self.winner is not None:
            if amount < self.winner.amount:
                return
            if amount < (self.winner.amount + self.min_bid_increment):
                return
        b = Bid(author=author, amount=amount, auction_id=self.auction_id)
        self.winner = b
        self.bids.append(b)
        return b

ALLOWED_TYPES: Final[dict[str, str]] = {'roll' : Roll.description[:Roll.description.index('\n')],
                                        'english': English.description[:English.description.index('\n')]}
