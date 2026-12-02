from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from discord import Interaction
from discord.ui import Modal

from ....i18n import LANGUAGE, get_language_from_auction_data_dict, get_translator
from ..common import AuctionTypes
from .modals import EnglishBidAmountModal, EnglishParametersModal

if TYPE_CHECKING:
    from ...select_auction_type import SelectAuctionTypeView


class Defaults:
    min_bid_increment: float = 0.0
    starting_price: float = 0.0
    language: LANGUAGE = LANGUAGE.EN


class English:
    def __init__(
        self,
        min_bid_increment: float = Defaults.min_bid_increment,
        starting_price: float = Defaults.starting_price,
        language: LANGUAGE = Defaults.language,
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

    def to_dict(self) -> dict:
        return {
            "auction_id": self.auction_id,
            "min_bid_increment": self.min_bid_increment,
            "starting_price": self.starting_price,
        }


@dataclass(slots=True)
class EnglishAuctionType:
    id: str = field(default=AuctionTypes.ENGLISH.value, init=False)

    @staticmethod
    def generic_description(_: Callable[[str], str]) -> str:
        return _(
            "Open ascending price auction. A minimum bidding increment can be set. "
            "Highest bid wins.\n"
        )  # max 100 chars before '\n'

    def create_parameters(self, **kwargs: Any) -> English:
        return English(
            kwargs.get("min_bid_increment", Defaults.min_bid_increment),
            kwargs.get("starting_price", Defaults.starting_price),
            kwargs.get("language", Defaults.language),
        )

    def create_configuration_modal(self, parent_view: SelectAuctionTypeView) -> Modal:
        return EnglishParametersModal(parent_view)

    def get_embed_title(self, parameters: Any) -> str:
        del parameters
        return AuctionTypes.ENGLISH.value

    async def handle_bid(self, interaction: Interaction, auction_data: dict) -> None:
        await interaction.response.send_modal(
            EnglishBidAmountModal(
                auction_data, get_language_from_auction_data_dict(auction_data)
            )
        )
