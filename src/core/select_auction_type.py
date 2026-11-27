import logging

from discord import ButtonStyle, Interaction, InteractionMessage, SelectOption
from discord.ui import Button, Modal, Select, TextInput, View

from ..i18n import get_translator
from .auction_modal import AuctionModal
from .types import AUCTION_TYPES, AuctionGenericParams, AuctionTypes

logger = logging.getLogger(__name__)


class SelectAuctionTypeView(View):
    def __init__(
        self,
        auction_generic_params: AuctionGenericParams,
        message: InteractionMessage | None = None,
    ):
        super().__init__()
        self.selected_auction_type: str | None = None
        self.message = message
        self.auction_generic_params = auction_generic_params

        self.add_item(SelectAuctionType(self))


class SelectAuctionType(Select):
    def __init__(self, parent_view: SelectAuctionTypeView):
        self.parent_view = parent_view
        _ = get_translator(self.parent_view.auction_generic_params.language).gettext

        options = [
            SelectOption(
                label=k.value,
                description=cls.generic_description(_)[
                    : cls.generic_description(_).index("\n")
                ],
            )
            for k, cls in AUCTION_TYPES.items()
        ]
        super().__init__(
            placeholder=_("Choose an option..."),
            options=options,
            min_values=1,
            max_values=1,
        )

    async def callback(self, interaction: Interaction):
        self.parent_view.selected_auction_type = self.values[0].lower()
        if self.values[0].lower() == AuctionTypes.ROLL.value:
            await interaction.response.send_modal(RollParametersModal(self.parent_view))
        elif self.values[0].lower() == AuctionTypes.ENGLISH.value:
            await interaction.response.send_modal(
                EnglishParametersModal(self.parent_view)
            )

        if self.parent_view.message is not None:
            await self.parent_view.message.delete()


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


class RollParametersModal(Modal):
    def __init__(self, parent_view: SelectAuctionTypeView):
        self.parent_view = parent_view
        _ = get_translator(self.parent_view.auction_generic_params.language).gettext
        super().__init__(title=_("Roll Auction Parameters"))

        self.min_value: TextInput = TextInput(
            label=_("Minimum Value"),
            placeholder=_("Enter the minimum roll value"),
            default="1",
            required=True,
        )
        self.max_value: TextInput = TextInput(
            label=_("Maximum Value"),
            placeholder=_("Enter the maximum roll value"),
            default="100",
            required=True,
        )
        self.add_item(self.min_value)
        self.add_item(self.max_value)

    async def on_submit(self, interaction: Interaction):
        _ = get_translator(self.parent_view.auction_generic_params.language).gettext
        min_value = int(self.min_value.value)
        max_value = int(self.max_value.value)
        if min_value >= max_value:
            await interaction.response.send_message(
                _("Error: Minimum value must be less than maximum value."),
                ephemeral=True,
            )
            return
        self.parent_view.auction_generic_params.auction_type = (
            self.parent_view.selected_auction_type
        )
        self.parent_view.auction_generic_params.auction_params = {
            "min_value": min_value,
            "max_value": max_value,
        }

        intermediate_button_view = IntermediateButtonView(self.parent_view)
        await interaction.response.send_message(
            _("Roll parameters set. Proceed to enter generic auction info."),
            view=intermediate_button_view,
            ephemeral=True,
        )
        message: InteractionMessage = await interaction.original_response()
        intermediate_button_view.message = message


class IntermediateButtonView(View):
    def __init__(
        self,
        parent_view: SelectAuctionTypeView,
        message: InteractionMessage | None = None,
    ):
        super().__init__()
        self.parent_view = parent_view
        self.message = message

        _ = get_translator(self.parent_view.auction_generic_params.language).gettext

        self.continue_button = Button["IntermediateButtonView"](
            label=_("Continue"),
            style=ButtonStyle.primary,
        )
        self.continue_button.callback = self.continue_callback
        self.add_item(self.continue_button)

    async def continue_callback(self, interaction: Interaction):
        _ = get_translator(self.parent_view.auction_generic_params.language).gettext
        if self.message is None:
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return
        self.parent_view.auction_generic_params.channel = self.message.channel

        try:
            data = self.parent_view.auction_generic_params.to_dict(
                assert_keys_not_none=("auction_type", "channel")
            )
        except KeyError:
            logger.exception(
                f"Either 'auction_type' or 'channel' is None: {self.parent_view.auction_generic_params.to_dict()}"
            )
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        await interaction.response.send_modal(AuctionModal(**data))
        await self.message.delete()
