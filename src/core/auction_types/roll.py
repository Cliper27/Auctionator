from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from discord import Interaction
from discord.ui import Modal

from ...i18n import LANGUAGE, get_translator
from ..select_auction_type import RollParametersModal, SelectAuctionTypeView
from .common import AuctionTypes


class RollEmbedTitleParams(Protocol):
    min_value: int
    max_value: int


class Defaults:
    min_value: int = 1
    max_value: int = 100
    language: LANGUAGE = LANGUAGE.EN


class Roll:
    def __init__(
        self,
        min_value: int = Defaults.min_value,
        max_value: int = Defaults.max_value,
        language: LANGUAGE = Defaults.language,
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


@dataclass(slots=True)
class RollAuctionType:
    id: str = field(default=AuctionTypes.ROLL.value, init=False)
    supports_tie_breaking: bool = field(default=True, init=False)

    @staticmethod
    def generic_description(_: Callable[[str], str]) -> str:
        return _(
            "Each person rolls a random number from `min_value` to `max_value`. "
            "The highest number wins.\n"
            "Numbers are integers. By default, there can be several winners. "
            "To break a tie, all winners reroll."
        )  # max 100 chars before '\n'

    def create_parameters(self, **kwargs: Any) -> Roll:
        return Roll(
            kwargs.get("min_value", Defaults.min_value),
            kwargs.get("max_value", Defaults.max_value),
            kwargs.get("language", Defaults.language),
        )

    def create_configuration_modal(self, parent_view: SelectAuctionTypeView) -> Modal:
        return RollParametersModal(parent_view)

    def get_embed_title(self, parameters: RollEmbedTitleParams) -> str:
        return f"{AuctionTypes.ROLL.value} ({parameters.min_value} - {parameters.max_value})"

    async def handle_bid(self, interaction: Interaction, auction_data: dict) -> None:
        raise NotImplementedError("TODO")

    async def break_tie(self, interaction: Interaction, auction_data: dict) -> None:
        raise NotImplementedError("TODO")
