from dataclasses import dataclass
from typing import Any, Iterable, Final, ClassVar, TYPE_CHECKING
from enum import StrEnum

from discord import User, Member, Attachment
from discord.ext.commands import Bot

if TYPE_CHECKING:
    from discord.abc import MessageableChannel

from ..i18n import LANGUAGE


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
    generic_description: ClassVar[str] = (
        "Each player rolls a random number from `min_value` to `max_value`. "
        "The highest number wins.\n"
        "Numbers are integers. By default, there can be several winners. "
        "To break a tie, all winners reroll."
    )  # max 100 chars before '\n'

    def __init__(self, min_value: int = 1, max_value: int = 100):
        self.auction_id: int | None = None
        self.min_value = min_value
        self.max_value = max_value
        self.description: str = (
            f"Each player rolls a random number from `{min_value}` to `{max_value}`."
            "\nThe highest number wins."
            "\nTo break a tie, all winners reroll."
        )


class English:
    generic_description: ClassVar[str] = (
        "Open ascending price auction. A minimum bidding increment can be set."
        "Highest bid wins.\n"
    )  # max 100 chars before '\n'

    def __init__(self, min_bid_increment: float = 0.0, starting_price: float = 0.0):
        self.auction_id: int | None = None
        self.min_bid_increment = min_bid_increment
        self.starting_price = starting_price
        self.description: str = (
            "Open ascending price auction."
            f"\nMinimum bidding increment: `{min_bid_increment}`"
            f"\nStarting price: `{starting_price}`\n"
        )


class AuctionTypes(StrEnum):
    ROLL = "roll"
    ENGLISH = "english"


SUPPORTED_AUCTION_TYPES: Final[dict[AuctionTypes, str]] = {
    AuctionTypes.ROLL: Roll.generic_description[: Roll.generic_description.index("\n")],
    AuctionTypes.ENGLISH: English.generic_description[
        : English.generic_description.index("\n")
    ],
}


class AuctionState(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
