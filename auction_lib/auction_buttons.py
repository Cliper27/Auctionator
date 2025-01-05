from discord import ui, ButtonStyle, Interaction
from discord.ui import View, Button, button


class ButtonsView(ui.View):
    def __init__(self, parent_modal, message=None):
        super().__init__()
        self.message = message
        bid_button = BidButton(parent_modal, self)
        self.add_item(bid_button)
        self.add_item(AuctionControlButton(parent_modal, bid_button, self))
        self.add_item(DeleteButton(parent_modal, self))

class BidButton(ui.Button):
    def __init__(self, parent_modal, parent_view):
        super().__init__(label="Bid", style=ButtonStyle.danger, disabled=True)
        self.parent_modal = parent_modal
        self.parent_view = parent_view

    async def callback(self, interaction: Interaction):
        pass # TODO

class DeleteButton(ui.Button):
    def __init__(self, parent_modal, parent_view):
        super().__init__(label="Delete Auction", style=ButtonStyle.secondary)
        self.parent_modal = parent_modal
        self.parent_view = parent_view

    async def callback(self, interaction: Interaction):
        if not interaction.user.name == self.parent_modal.author:
            await interaction.response.send_message("You are not authorized to delete this auction!", ephemeral=True)
            return

        confirm_view = ConfirmationView(self.parent_modal, self.parent_view)
        await interaction.response.send_message(
            "This will permanently delete the auction. Are you sure?", view=confirm_view, ephemeral=True)
        message = await interaction.original_response()
        confirm_view.message = message

class ConfirmationView(View):
    def __init__(self, parent_modal, parent_view, message=None):
        super().__init__()
        self.message = message
        self.parent_modal = parent_modal
        self.parent_view = parent_view

    @button(label="Yes, delete the auction!", style=ButtonStyle.success)
    async def yes_button(self, interaction: Interaction, button_: Button):
        if self.parent_view.message:
            await self.parent_view.message.delete()
            self.parent_modal.auction_list.delete_auction_by_name(self.parent_modal.name)
            await self.message.delete()
            await interaction.response.send_message(f"Auction **{self.parent_modal.name}** has been deleted!", ephemeral=False)

    @button(label="No, not yet!", style=ButtonStyle.danger)
    async def no_button(self, interaction: Interaction, button_: Button):
        await self.message.delete()


class AuctionControlButton(ui.Button):
    def __init__(self, parent_modal, bid_button, parent_view):
        super().__init__(label="Start Auction", style=ButtonStyle.primary)
        self.parent_modal = parent_modal
        self.bid_button = bid_button
        self.parent_view = parent_view

    async def callback(self, interaction: Interaction):
        if not interaction.user.name == self.parent_modal.author:
            await interaction.response.send_message("You are not authorized to control this auction!", ephemeral=True)
            return

        if self.bid_button.disabled:
            self.bid_button.disabled = False
            self.bid_button.style = ButtonStyle.success
            self.label = "End Auction"
            self.parent_modal.auction_data.state = 'open'
            await interaction.response.send_message(f"Auction **{self.parent_modal.name}** has started!", ephemeral=False)
        else:
            self.bid_button.disabled = True
            self.bid_button.style = ButtonStyle.danger
            self.label = "Start Auction"
            self.parent_modal.auction_data.state = 'closed'
            await interaction.response.send_message(f"Auction **{self.parent_modal.name}** has ended!", ephemeral=False)

        if self.parent_view.message:
            await self.parent_view.message.edit(view=self.parent_view)