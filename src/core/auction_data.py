import logging
from dataclasses import dataclass

from discord import Attachment, Member, Message, User

from ..db import Database
from ..i18n import LANGUAGE
from .auction_registry import auction_type_registry
from .bid import Bid
from .generic_type import AuctionState

logger = logging.getLogger(__name__)


@dataclass
class Auction:
    name: str
    auction_type_name: str
    auction_params: dict
    author: User | Member
    language: LANGUAGE = LANGUAGE.EN
    message_: Message | None = None
    image: Attachment | None = None
    url: str | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        self.state: AuctionState = AuctionState.CLOSED
        self.bids: list[Bid] = []
        plugin = auction_type_registry.get(self.auction_type_name)
        self.auction = plugin.create_parameters(
            **self.auction_params, language=self.language
        )

        self.message_url = (
            f"https://discord.com/channels/{self.message_.guild.id}/{self.message_.channel.id}/{self.message_.id}"
            if self.message_ and self.message_.guild and self.message_.channel
            else None
        )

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
