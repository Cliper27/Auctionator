import logging

from discord import Interaction, InteractionMessage, SelectOption
from discord.ui import Select, View

from ..i18n import get_translator
from .auction_registry import auction_type_registry
from .generic_type import AuctionGenericParams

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

        options = []
        for plugin in auction_type_registry.all():
            description = plugin.generic_description(_).split("\n", 1)[0]
            options.append(SelectOption(label=plugin.id, description=description))
        super().__init__(
            placeholder=_("Choose an option..."),
            options=options,
            min_values=1,
            max_values=1,
        )

    async def callback(self, interaction: Interaction):
        self.parent_view.selected_auction_type = self.values[0].lower()
        plugin = auction_type_registry.get(self.parent_view.selected_auction_type)
        await interaction.response.send_modal(
            plugin.create_configuration_modal(self.parent_view)
        )

        if self.parent_view.message is not None:
            await self.parent_view.message.delete()
