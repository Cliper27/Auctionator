import logging
from typing import TYPE_CHECKING

from discord import ButtonStyle, Interaction, InteractionMessage
from discord.ui import Button, View

from ...i18n import get_translator

if TYPE_CHECKING:
    from ..select_auction_type import SelectAuctionTypeView

logger = logging.getLogger(__name__)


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
        from ..auction_modal import AuctionModal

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
