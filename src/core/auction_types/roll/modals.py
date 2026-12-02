import logging
from typing import TYPE_CHECKING

from discord import Interaction, InteractionMessage
from discord.ui import Modal, TextInput

from ....i18n import get_translator
from ..selection import IntermediateButtonView

if TYPE_CHECKING:
    from ...select_auction_type import SelectAuctionTypeView

logger = logging.getLogger(__name__)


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
