from dataclasses import dataclass
from typing import Optional

from discord import Message, Interaction

from .auction_types import ALLOWED_TYPES, Bid, Roll, English

@dataclass
class Auction:
    name: str
    auction_type_name: str
    auction_params: dict
    author: Interaction.user
    message: Message
    image: Optional[str] = None
    url: Optional[str] = None
    description: Optional[str] = None

    def __post_init__(self):
        self.state: str = 'closed'
        self.bids: list[Bid] = []
        if self.auction_type_name not in ALLOWED_TYPES:
            raise NotImplementedError(f'Auction type {self.auction_type_name} not implemented.')

        if self.auction_type_name.lower() == 'roll':
            self.auction = Roll(**self.auction_params)
        if self.auction_type_name.lower() == 'english':
            self.auction = English(**self.auction_params)

        self.message_url = f"[{self.name}](https://discord.com/channels/{self.message.guild.id}/{self.message.channel.id}/{self.message.id})"


    def __str__(self):
        return (
            f"Auction Details:\n"
            f"Name: {self.name}\n"
            f"Auction Type: {self.auction_type_name}\n"
            f"Image: {self.image or 'None'}\n"
            f"URL: {self.url or 'None'}\n"
            f"Description: {self.description or 'No description provided.'}\n"
            f"Author: {self.author.name}"
        )

class AuctionsList:
    def __init__(self):
        self.auctions: list[Auction] = []
        self.names: list[str] = []
        self.messages: list[Message] = []

    def add_auction(self, new_auction: Auction) -> int:
        if not isinstance(new_auction, Auction):
            print(type(new_auction))
            print('Not an auction.')
            return -1
        if new_auction.name in self.names:
            print('Auction already exists.')
            return 1
        self.auctions.append(new_auction)
        self.names.append(new_auction.name)
        self.messages.append(new_auction.message)
        print(f'Auction created successfully in Guild {new_auction.message.guild.id}.')
        return 0

    def delete_auction(self, auction: Auction):
        for au in self.auctions:
            if au.name == auction.name:
                self.auctions.remove(au)
                self.names.remove(auction.name)
                self.messages.remove(auction.message)
                print('Auction deleted successfully.')
                return
        print('Auction not found.')

    def delete_auction_by_name(self, auction_name: str):
        for au in self.auctions:
            if au.name == auction_name:
                self.auctions.remove(au)
                self.names.remove(auction_name)
                self.messages.remove(au.message)
                print(f'Auction deleted successfully in Guild {au.message.guild.id}.')
                return
        print('Auction not found.')

    def __len__(self):
        return len(self.names)

    def __str__(self):
        s = ''
        for au in self.auctions:
            s += f'**{au.message_url}** \t `{au.state}`\n'
        if not s:
            s = '*There are no auctions at this moment.*'
        return s