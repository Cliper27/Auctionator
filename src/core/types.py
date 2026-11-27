from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from discord import Attachment, Member, User
from discord.ext.commands import Bot

if TYPE_CHECKING:
    from discord.abc import MessageableChannel

from ..i18n import LANGUAGE, get_translator


@dataclass
class AuctionGenericParams:
    name: str
    bot: Bot
    author: User | Member
    language: LANGUAGE
    image: Attachment | None = None
    auction_type: str | None = None
    auction_params: dict | None = None
    channel: MessageableChannel | None = None

    def to_dict(
        self, assert_keys_not_none: Iterable[str] | None = None
    ) -> dict[str, Any]:
        result: dict[str, Any] = {
            "name": self.name,
            "bot": self.bot,
            "author": self.author,
            "image": self.image,
            "language": self.language,
            "auction_type": self.auction_type,
            "auction_params": self.auction_params,
            "channel": self.channel,
        }

        if assert_keys_not_none:
            for k, v in result.items():
                if k in assert_keys_not_none and v is None:
                    raise KeyError(k)

        return result


class Roll:
    def __init__(
        self, min_value: int = 1, max_value: int = 100, language: LANGUAGE = LANGUAGE.EN
    ) -> None:
        self.auction_id: int | None = None
        self.min_value = min_value
        self.max_value = max_value
        self.language = language

    @property
    def description(self) -> str:
        _ = get_translator(self.language).gettext
        return _(
            "Each person rolls a random number from `%(min_value)d` to `%(max_value)d`.\n"
            "The highest number wins.\n"
            "To break a tie, all winners reroll."
        ) % {"min_value": self.min_value, "max_value": self.max_value}

    @staticmethod
    def generic_description(_: Callable[[str], str]) -> str:
        return _(
            "Each person rolls a random number from `min_value` to `max_value`. "
            "The highest number wins.\n"
            "Numbers are integers. By default, there can be several winners. "
            "To break a tie, all winners reroll."
        )  # max 100 chars before '\n'


class English:
    def __init__(
        self,
        min_bid_increment: float = 0.0,
        starting_price: float = 0.0,
        language: LANGUAGE = LANGUAGE.EN,
    ):
        self.auction_id: int | None = None
        self.min_bid_increment = min_bid_increment
        self.starting_price = starting_price
        self.language = language

    @property
    def description(self) -> str:
        _ = get_translator(self.language).gettext
        return _(
            "Open ascending price auction.\n"
            "Minimum bidding increment: `%(min_bid_increment)d`\n"
            "Starting price: `%(starting_price)d`\n"
        ) % {
            "min_bid_increment": self.min_bid_increment,
            "starting_price": self.starting_price,
        }

    @staticmethod
    def generic_description(_: Callable[[str], str]) -> str:
        return _(
            "Open ascending price auction. A minimum bidding increment can be set. "
            "Highest bid wins.\n"
        )  # max 100 chars before '\n'


class AuctionTypes(StrEnum):
    ROLL = "roll"
    ENGLISH = "english"


AUCTION_TYPES: dict[AuctionTypes, type[English | Roll]] = {
    AuctionTypes.ROLL: Roll,
    AuctionTypes.ENGLISH: English,
}


class AuctionState(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
