from collections.abc import Callable
from enum import StrEnum
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

from discord import Interaction
from discord.ui import Modal

from ...i18n import LANGUAGE

if TYPE_CHECKING:
    from ..select_auction_type import SelectAuctionTypeView


class AuctionTypes(StrEnum):
    ROLL = "roll"
    ENGLISH = "english"


class AuctionParams(Protocol):
    auction_id: int | None
    language: LANGUAGE

    @property
    def description(self) -> str: ...

    def to_dict(self) -> dict: ...


@runtime_checkable
class AuctionType(Protocol):
    id: str

    @staticmethod
    def generic_description(_: Callable[[str], str]) -> str: ...

    def create_parameters(self, **kwargs: Any) -> AuctionParams: ...

    def create_configuration_modal(
        self, parent_view: SelectAuctionTypeView
    ) -> Modal: ...

    def get_embed_title(self, parameters: Any) -> str: ...

    async def handle_bid(
        self, interaction: Interaction, auction_data: dict
    ) -> None: ...


@runtime_checkable
class TieBreakableAuctionType(AuctionType, Protocol):
    async def break_tie(self, interaction: Interaction, auction_data: dict) -> None: ...
