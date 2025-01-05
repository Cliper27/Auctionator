import random
from dataclasses import dataclass
from typing import Final, ClassVar
from datetime import datetime

@dataclass
class Bid:
    author: str
    amount: float | int

    def __post_init__(self):
        self.timestamp: datetime = datetime.now()

    def __str__(self):
        return f"{self.author}: {self.amount}"

class Bids(list):
    def __init__(self, *args):
        super().__init__(*args)

    @property
    def amounts(self):
        return list(map(lambda x: x.amount, self))

    @property
    def authors(self):
        return list(map(lambda x: x.author, self))

    def get_highest_bids(self):
        highest_amount = max(self.amounts)
        highest_bids = Bids([b for b in self if b.amount == highest_amount])
        return highest_bids

    def __str__(self):
        return "\n".join([b.__str__() for b in self])

class GenericAuction:
    def bid(self, author: str):
        raise NotImplementedError

    def get_winning_bids(self, bids: Bids[Bid]) -> Bids[Bid]:
        return bids.get_highest_bids()

    def untie(self, bids: Bids[Bid]) -> Bids[Bid]:
        raise NotImplementedError

@dataclass
class Roll(GenericAuction):
    description: ClassVar[str] = ("Each player rolls a random number from `min_value` to `max_value`. "
                                  "The highest number wins.\n"
                                  "Numbers are integers. By default, there can be several winners. "
                                  "To untie, all winners reroll.") # max 100 chars before '\n'
    min_value: int=1
    max_value: int=100

    def bid(self, author: str):
        return Bid(author=author, amount=random.randint(self.min_value, self.max_value))

    def untie(self, bids: Bids[Bid]) -> Bids[Bid]:
        if len(bids) < 2:
            return bids
        new_bids = Bids([self.bid(author=b.author) for b in bids])
        winning_bids = self.get_winning_bids(new_bids)
        return self.untie(winning_bids)


ALLOWED_TYPES: Final[dict[str, str]] = {'roll' : Roll.description[:Roll.description.index('\n')]}

if __name__ == '__main__':
    print(len(Roll.description))
    print(len(ALLOWED_TYPES['roll']))
    auction = Roll()
    bids_ = Bids([auction.bid('Name1'),
                  auction.bid('Name2'),
                  auction.bid('Name3'),
                  auction.bid('Name4'),
                  auction.bid('Name5'),
                  auction.bid('Name6')])
    winners = auction.get_winning_bids(bids_)
    print(bids_)
    if len(bids_.amounts) != len(set(bids_.amounts)):
        untied_winners = auction.untie(winners)
        print('------------')
        print(untied_winners)

    bids_.sort(key=lambda b: b.amount)
    print('------------')
    print(bids_)
