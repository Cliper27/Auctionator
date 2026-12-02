import logging
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol

from discord import Interaction
from discord.ui import Modal

from ....db import Database
from ....i18n import LANGUAGE, get_language_from_auction_data_dict, get_translator
from ...bid import Bid
from ..common import AuctionTypes
from .modals import RollParametersModal

if TYPE_CHECKING:
    from ...select_auction_type import SelectAuctionTypeView

logger = logging.getLogger(__name__)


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

    def to_dict(self) -> dict:
        return {
            "auction_id": self.auction_id,
            "min_value": self.min_value,
            "max_value": self.max_value,
        }


@dataclass(slots=True)
class RollAuctionType:
    id: str = field(default=AuctionTypes.ROLL.value, init=False)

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
        _ = get_translator(get_language_from_auction_data_dict(auction_data)).gettext

        if interaction.message is None:
            logger.error("interaction.message is None in RollAuctionType.handle_bid")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_type = auction_data["auction"]["type"]
        auction_id = auction_data["auction"]["id"]
        auction_params = auction_data[f"{auction_type}_params"]
        bid_authors = {b["author_id"] for b in auction_data["bids"]}

        if interaction.user.id in bid_authors:
            await interaction.response.send_message(
                _(
                    "This auction only accepts one bid per person... and you already submitted yours!"
                ),
                ephemeral=True,
            )
            return

        await interaction.response.defer()

        bid = Bid(
            interaction.user,
            random.randint(auction_params["min_value"], auction_params["max_value"]),
            auction_id,
        )
        bids = auction_data["bids"] + [
            {"amount": bid.amount, "author_id": bid.author.id}
        ]
        highest_amount = max([b["amount"] for b in bids])
        winning_amounts = [b["amount"] for b in bids if b["amount"] == highest_amount]
        value_usr, value_bid = "", ""
        for b in bids:
            if b["amount"] in winning_amounts:
                value_usr += f"<@{b['author_id']}> 🏆\n"
                value_bid += f"`{int(b['amount'])}`\n"
            else:
                value_usr += f"<@{b['author_id']}>\n"
                value_bid += f"`{int(b['amount'])}`\n"

        new_embed = interaction.message.embeds[0]
        new_embed.set_field_at(-3, name=_("Bids"), value="", inline=False)
        new_embed.set_field_at(-2, name="", value=value_usr, inline=True)
        new_embed.set_field_at(-1, name="", value=value_bid, inline=True)
        await interaction.message.edit(embed=new_embed, attachments=[])

    async def break_tie(self, interaction: Interaction, auction_data: dict) -> None:
        _ = get_translator(get_language_from_auction_data_dict(auction_data)).gettext
        if interaction.message is None:
            logger.error("interaction.message is None in BreakTieButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_id = auction_data["auction"]["id"]
        auction_type = auction_data["auction"]["type"]
        auction_params = auction_data[f"{auction_type}_params"]

        await interaction.response.defer()

        new_embed = interaction.message.embeds[0]
        value_usr = new_embed.fields[-2].value
        value_bid = new_embed.fields[-1].value

        if value_usr is None:
            value_usr = ""
        if value_bid is None:
            value_bid = ""

        old_bids = auction_data["bids"]
        tie_breakers = [b.get("tie_breaker", 0) for b in old_bids]
        if not all(x == 0 for x in tie_breakers):
            old_bids = [b for b in old_bids if b["tie_breaker"] == 1]
        highest_amount = max([b["amount"] for b in old_bids])
        old_winning_bids = [b for b in old_bids if b["amount"] == highest_amount]
        old_winning_bids_authors = [
            b["author_id"] for b in old_winning_bids if b["amount"] == highest_amount
        ]
        if len(old_winning_bids) >= 2:
            new_bids = []
            for b in old_winning_bids:
                new_amount = random.randint(
                    auction_params["min_value"], auction_params["max_value"]
                )
                bid_id = Database.insert_bid(
                    b["author_id"],
                    Database.get_author_name(b["author_id"]) or "",
                    new_amount,
                    auction_id,
                    tie_breaker=1,
                )
                new_bids.append(
                    {
                        "author_id": b["author_id"],
                        "amount": new_amount,
                        "id": bid_id,
                        "auction_id": auction_id,
                    }
                )
            highest_amount = max([b["amount"] for b in new_bids])
            new_winning_bids = [b for b in new_bids if b["amount"] == highest_amount]
            new_winning_bids_authors = [
                b["author_id"]
                for b in new_winning_bids
                if b["amount"] == highest_amount
            ]

            lines_usr = value_usr.split("\n")
            lines_bid = value_bid.split("\n")
            if not lines_usr[-1]:
                lines_usr = lines_usr[:-1]
            if not lines_bid[-1]:
                lines_bid = lines_bid[:-1]
            updated_lines_usr = []
            updated_lines_bid = []
            for line_usr, line_bid, old_b in zip(lines_usr, lines_bid, old_bids):
                if old_b["author_id"] in old_winning_bids_authors:
                    line_usr = line_usr.replace("🏆", "")
                    for new_b in new_bids:
                        if new_b["author_id"] == old_b["author_id"]:
                            line_bid = f"{line_bid}, `{int(new_b['amount'])}`"
                            if new_b["author_id"] in new_winning_bids_authors:
                                line_usr += "🏆"
                updated_lines_usr.append(line_usr)
                updated_lines_bid.append(line_bid)
            value_usr = "\n".join(updated_lines_usr)
            value_bid = "\n".join(updated_lines_bid)

        new_embed.set_field_at(-3, name=_("Bids"), value="", inline=False)
        new_embed.set_field_at(-2, name="", value=value_usr, inline=True)
        new_embed.set_field_at(-1, name="", value=value_bid, inline=True)
        await interaction.message.edit(embed=new_embed, attachments=[])
