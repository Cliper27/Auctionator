from dataclasses import dataclass
from typing import Optional
import logging

from discord import Message, Attachment, User, Member

from .types import SUPPORTED_AUCTION_TYPES, Roll, English, AuctionTypes, AuctionState
from .bid import Bid
from ..db import Database
from ..i18n import LANGUAGE


logger = logging.getLogger(__name__)


@dataclass
class Auction:
    name: str
    auction_type_name: str
    auction_params: dict
    author: User | Member
    language: LANGUAGE = LANGUAGE.EN
    message_: Message | None = None
    image: Optional[Attachment] = None
    url: Optional[str] = None
    description: Optional[str] = None

    def __post_init__(self):
        self.state: AuctionState = AuctionState.CLOSED
        self.bids: list[Bid] = []
        if self.auction_type_name not in SUPPORTED_AUCTION_TYPES:
            raise NotImplementedError(
                f"Auction type {self.auction_type_name} not implemented."
            )

        if self.auction_type_name.lower() == AuctionTypes.ROLL.value:
            self.auction = Roll(**self.auction_params)
        if self.auction_type_name.lower() == AuctionTypes.ENGLISH.value:
            self.auction = English(**self.auction_params)

        if self.message_ and self.message_.guild and self.message_.channel:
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
        self.message_url = f"https://discord.com/channels/{message.guild.id}/{message.channel.id}/{message.id}"
        Database.insert_message(self)

    def __str__(self):
        img = self.image.url if self.image and self.image.url else "None"
        return (
            f"Auction Details:\n"
            f"Name: {self.name}\n"
            f"Auction Type: {self.auction_type_name}\n"
            f"Image: {img or 'None'}\n"
            f"URL: {self.url or 'None'}\n"
            f"Description: {self.description or 'No description provided.'}\n"
            f"Author: {self.author.name}"
        )

    def close(self):
        if self.auction.auction_id is None:
            logger.error("self.auction.auction_id is None in Auction.close")
            return

        Database.close_auction(self.auction.auction_id)
        self.state = AuctionState.CLOSED

    def open(self):
        if self.auction.auction_id is None:
            logger.error("self.auction.auction_id is None in Auction.open")
            return

        Database.open_auction(self.auction.auction_id)
        self.state = AuctionState.OPEN

    def delete(self):
        if self.auction.auction_id is None:
            logger.error("self.auction.auction_id is None in Auction.delete")
            return

        Database.delete_auction_by_id(self.auction.auction_id)
