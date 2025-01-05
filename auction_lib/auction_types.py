import random
from dataclasses import dataclass
from typing import Final, ClassVar
from datetime import datetime

from discord import Interaction

@dataclass
class Bid:
    author: Interaction.user
    amount: float | int

    def __post_init__(self):
        self.timestamp: datetime = datetime.now()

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
        self.bids = Bids()
        self.winning_bids = Bids()

    def bid(self, author: str):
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

    def bid(self, author: str) -> Bid:
        b = Bid(author=author, amount=random.randint(self.min_value, self.max_value))
        self.bids.append(b)
        return b

    def break_tie(self) -> tuple[Bids[Bid], Bids[Bid]]:
        if len(self.winning_bids) < 2:
            return self.winning_bids, self.bids
        new_bids_ = Bids([self.bid(author=b.author) for b in self.winning_bids])
        self.get_winning_bids(new_bids_)
        return self.winning_bids, new_bids_

    # def break_tie_recursive(self) -> Bids[Bid]:
    #     if len(self.winning_bids) < 2:
    #         return self.winning_bids
    #     new_bids_ = Bids([self.bid(author=b.author) for b in self.winning_bids])
    #     self.winning_bids = Roll.get_winning_bids(new_bids_)
    #     return self.break_tie_recursive()


ALLOWED_TYPES: Final[dict[str, str]] = {'roll' : Roll.description[:Roll.description.index('\n')]}

if __name__ == '__main__':
    auction = Roll(min_value=1, max_value=3)
    auction.bid('Pepe1')
    auction.bid('Pepe2')
    auction.bid('Pepe3')
    auction.bid('Pepe4')
    auction.bid('Pepe5')

    print(auction.bids)
    print('-----------')
    print(auction.winning_bids)

    wb, nb = auction.break_tie()
    print('==============')
    print(nb)
    print('------------')
    print(wb)