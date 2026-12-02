from collections.abc import Callable
from enum import StrEnum
from typing import Protocol

from ..i18n import LANGUAGE, get_translator
from .auction_registry import AuctionTypePlugin, auction_type_registry
from .select_auction_type import (
    EnglishParametersModal,
    RollParametersModal,
    SelectAuctionTypeView,
)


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


class RollEmbedTitleParams(Protocol):
    min_value: int
    max_value: int


def roll_embed_title_params(params: RollEmbedTitleParams) -> str:
    return f"{AuctionTypes.ROLL.value} ({params.min_value} - {params.max_value})"


auction_type_registry.register(
    AuctionTypePlugin[SelectAuctionTypeView, RollEmbedTitleParams](
        id=AuctionTypes.ROLL.value,
        parameters_class=Roll,
        generic_description=Roll.generic_description,
        configuration_modal_factory=RollParametersModal,
        supports_tie_breaking=True,
        embed_title_factory=roll_embed_title_params,
    )
)
auction_type_registry.register(
    AuctionTypePlugin[SelectAuctionTypeView, object](
        id=AuctionTypes.ENGLISH.value,
        parameters_class=English,
        generic_description=English.generic_description,
        configuration_modal_factory=EnglishParametersModal,
    )
)


# Backwards-compatible mapping for any external code importing AUCTION_TYPES.
# New application code should use auction_type_registry.
AUCTION_TYPES: dict[AuctionTypes, type[English | Roll]] = {
    AuctionTypes(plugin.id): plugin.parameters_class
    for plugin in auction_type_registry.all()
}
