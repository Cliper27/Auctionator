from dataclasses import dataclass
from typing import Optional

from discord import Message, Interaction, Attachment

from .auction_types import ALLOWED_TYPES, Bid, Roll, English
from sqlite_db import Database

@dataclass
class Auction:
    name: str
    auction_type_name: str
    auction_params: dict
    author: Interaction.user
    message_: Message = None
    image: Optional[Attachment] = None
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

        if self.message_:
            self.message_url = f"https://discord.com/channels/{self.message_.guild.id}/{self.message_.channel.id}/{self.message_.id}"
        else:
            self.message_url = None

        self.auction.auction_id = Database.insert_auction(self)

    @property
    def message(self):
        return self.message_

    @message.setter
    def message(self, message):
        self.message_ = message
        self.message_url = f"https://discord.com/channels/{self.message_.guild.id}/{self.message_.channel.id}/{self.message_.id}"
        Database.insert_message(self)

    def __str__(self):
        return (
            f"Auction Details:\n"
            f"Name: {self.name}\n"
            f"Auction Type: {self.auction_type_name}\n"
            f"Image: {self.image.url or 'None'}\n"
            f"URL: {self.url or 'None'}\n"
            f"Description: {self.description or 'No description provided.'}\n"
            f"Author: {self.author.name}"
        )

    def close(self):
        Database.close_auction(self.auction.auction_id)
        self.state: str = 'closed'

    def open(self):
        Database.open_auction(self.auction.auction_id)
        self.state: str = 'open'

    def delete(self):
        Database.delete_auction_by_id(self.auction.auction_id)
