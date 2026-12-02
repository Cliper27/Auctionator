import logging
from typing import TYPE_CHECKING

from discord import ButtonStyle, Interaction, Message
from discord.ui import Button, Modal, TextInput, View

from ....i18n import LANGUAGE, get_translator
from ...bid import Bid
from ..selection import IntermediateButtonView

if TYPE_CHECKING:
    from ...select_auction_type import SelectAuctionTypeView

logger = logging.getLogger(__name__)


class EnglishParametersModal(Modal):
    def __init__(self, parent_view: SelectAuctionTypeView):
        self.parent_view = parent_view
        _ = get_translator(self.parent_view.auction_generic_params.language).gettext
        super().__init__(title=_("English Auction Parameters"))

        self.starting_price: TextInput = TextInput(
            label=_("Starting Price"),
            placeholder=_("Enter the starting price"),
            default="0",
            required=True,
        )
        self.min_bid_increment: TextInput = TextInput(
            label=_("Minimum bidding increment"),
            placeholder=_("Enter the minimum bidding increment"),
            default="0",
            required=True,
        )
        self.add_item(self.starting_price)
        self.add_item(self.min_bid_increment)

    async def on_submit(self, interaction: Interaction):
        _ = get_translator(self.parent_view.auction_generic_params.language).gettext
        min_bid_increment = float(self.min_bid_increment.value)
        starting_price = float(self.starting_price.value)
        if min_bid_increment < 0:
            await interaction.response.send_message(
                _("Error: Minimum bidding increment must be equal or greater than 0."),
                ephemeral=True,
            )
            return
        self.parent_view.auction_generic_params.auction_type = (
            self.parent_view.selected_auction_type
        )
        self.parent_view.auction_generic_params.auction_params = {
            "min_bid_increment": min_bid_increment,
            "starting_price": starting_price,
        }

        intermediate_button_view = IntermediateButtonView(self.parent_view)
        await interaction.response.send_message(
            _("English parameters set. Proceed to enter generic auction info."),
            view=intermediate_button_view,
            ephemeral=True,
        )
        message = await interaction.original_response()
        intermediate_button_view.message = message


class EnglishBidAmountModal(Modal):
    def __init__(self, auction_data, language: LANGUAGE = LANGUAGE.EN):
        self.language = language
        _ = get_translator(self.language).gettext
        super().__init__(title=_("Bid amount"))

        self.auction_data = auction_data
        self.bid_amount: float | int = 0
        self.bid_amount_ti: TextInput = TextInput(
            label=_("Bid amount"), placeholder=_("Enter bid amount"), required=True
        )
        self.add_item(self.bid_amount_ti)

    async def on_submit(self, interaction: Interaction):
        _ = get_translator(self.language).gettext
        try:
            self.bid_amount = float(self.bid_amount_ti.value)
        except ValueError:
            logger.exception(
                "User did not enter a valid number in EnglishBidAmountModal.on_submit"
            )
            await interaction.response.send_message(
                _("Error: Please enter a number."), ephemeral=True
            )
            return
        if self.bid_amount <= 0:
            await interaction.response.send_message(
                _("Error: Bid amount must be greater than 0."), ephemeral=True
            )
            return
        auction_type = self.auction_data["auction"]["type"]
        min_bid_increment = self.auction_data[f"{auction_type}_params"][
            "min_bid_increment"
        ]
        starting_price = self.auction_data[f"{auction_type}_params"]["starting_price"]
        if not self.auction_data["bids"]:
            highest_amount = 0
            if self.bid_amount < starting_price:
                await interaction.response.send_message(
                    _(
                        "Error: Bid amount must be greater or equal than the starting price."
                    ),
                    ephemeral=True,
                )
                return
        else:
            highest_amount = max([b["amount"] for b in self.auction_data["bids"]])

        if self.bid_amount <= highest_amount:
            await interaction.response.send_message(
                _("Error: Bid amount must be greater than the previous."),
                ephemeral=True,
            )
            return
        if self.bid_amount < (highest_amount + min_bid_increment):
            await interaction.response.send_message(
                _("Error: The minimum bidding increment is %(min_bid_increment)d.")
                % {"min_bid_increment": min_bid_increment},
                ephemeral=True,
            )
            return

        submit_bid_button_view = SubmitAmountButtonView(
            interaction, self.bid_amount, self.auction_data, language=self.language
        )
        await interaction.response.send_message(
            "", view=submit_bid_button_view, ephemeral=True
        )
        message = await interaction.original_response()
        submit_bid_button_view.message = message


class SubmitAmountButtonView(View):
    def __init__(
        self,
        prev_interaction: Interaction,
        bid_amount: float,
        auction_data: dict,
        language: LANGUAGE = LANGUAGE.EN,
        message: Message | None = None,
    ):
        super().__init__()
        self.language = language
        self.prev_interaction = prev_interaction
        self.bid_amount = bid_amount
        self.message = message
        self.auction_data = auction_data

        _ = get_translator(self.language).gettext

        self.submit_button = Button["SubmitAmountButtonView"](
            label=_("Submit"),
            style=ButtonStyle.success,
        )
        self.submit_button.callback = self.submit_callback
        self.add_item(self.submit_button)

    async def submit_callback(self, interaction: Interaction) -> None:
        _ = get_translator(self.language).gettext
        if self.prev_interaction.message is None:
            logger.error(
                "self.prev_interaction.message is None in SubmitAmoutButtonView.submit_button"
            )
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return
        bid = Bid(interaction.user, self.bid_amount, self.auction_data["auction"]["id"])
        bids = self.auction_data["bids"] + [
            {"amount": bid.amount, "author_id": bid.author.id}
        ]
        bids = sorted(bids, key=lambda x: x["amount"], reverse=True)
        value_usr, value_bid = "", ""
        for i, b in enumerate(bids):
            a = int(b["amount"]) if b["amount"].is_integer() else b["amount"]
            if i == 0:
                value_usr += f"<@{b['author_id']}> 🏆\n"
                value_bid += f"`{a}`\n"
            else:
                value_usr += f"<@{b['author_id']}>\n"
                value_bid += f"`{a}`\n"

        new_embed = self.prev_interaction.message.embeds[0]
        new_embed.set_field_at(-3, name=_("Bids"), value="", inline=False)
        new_embed.set_field_at(-2, name="", value=value_usr, inline=True)
        new_embed.set_field_at(-1, name="", value=value_bid, inline=True)
        await self.prev_interaction.message.edit(embed=new_embed, attachments=[])
        if self.message is not None:
            await self.message.delete()
