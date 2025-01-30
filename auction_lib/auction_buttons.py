from discord import ui, ButtonStyle, Interaction, Embed
from discord.ui import View, Button, button, Modal, TextInput


class ButtonsView(ui.View):
    def __init__(self, parent_modal, message=None):
        super().__init__()
        self.message = message
        bid_button = BidButton(parent_modal, self)
        self.add_item(bid_button)
        break_tie_button = BreakTieButton(parent_modal, self)
        self.add_item(break_tie_button)
        self.add_item(AuctionControlButton(parent_modal, bid_button, break_tie_button, self))
        self.add_item(DeleteButton(parent_modal, self))

class BidButton(ui.Button):
    def __init__(self, parent_modal, parent_view):
        super().__init__(label="Bid", style=ButtonStyle.danger, disabled=True)
        self.parent_modal = parent_modal
        self.parent_view = parent_view

    async def callback(self, interaction: Interaction):
        auction_type = self.parent_modal.auction_data.auction_type_name.lower()
        if auction_type == 'roll':
            if interaction.user.name in self.parent_modal.auction_data.auction.bids.authors:
                await interaction.response.send_message("This auction only accepts one bid per player... "
                                                        "and you already submitted yours!", ephemeral=True)
                return

            await interaction.response.defer()

            self.parent_modal.auction_data.auction.bid(interaction.user)
            bids = self.parent_modal.auction_data.auction.bids
            winning_bids = self.parent_modal.auction_data.auction.get_winning_bids(bids)
            value_usr, value_bid = '', ''
            for b in bids:
                if b in winning_bids:
                    value_usr += f'<@{b.author.id}> 🏆\n'
                    value_bid += f'`{b.amount}`\n'
                else:
                    value_usr += f'<@{b.author.id}>\n'
                    value_bid += f'`{b.amount}`\n'

            new_embed = self.parent_modal.embed
            new_embed.set_field_at(-3, name="Bids", value='', inline=False)
            new_embed.set_field_at(-2, name="", value=value_usr, inline=True)
            new_embed.set_field_at(-1, name="", value=value_bid, inline=True)
            await self.parent_view.message.edit(embed=new_embed)
        elif auction_type == 'english':
            await interaction.response.send_modal(EnglishBidAmountModal(self.parent_modal, self.parent_view))

class EnglishBidAmountModal(Modal, title="Bid amount"):
    def __init__(self, parent_modal, parent_view):
        super().__init__()
        self.parent_modal = parent_modal
        self.parent_view = parent_view
        self.bid_amount = 0
        self.bid_amount_ti = TextInput(
            label="Bid amount",
            placeholder="Enter bid amount",
            required=True
        )
        self.add_item(self.bid_amount_ti)

    async def on_submit(self, interaction: Interaction):
        self.bid_amount = float(self.bid_amount_ti.value)
        if self.bid_amount <= 0:
            await interaction.response.send_message("Error: Bid amount must be greater than 0.", ephemeral=True)
            return
        min_bid_increment = self.parent_modal.auction_data.auction.min_bid_increment
        if self.parent_modal.auction_data.auction.winner is None:
            winner_amount = 0
        else:
            winner_amount = self.parent_modal.auction_data.auction.winner.amount
        if self.bid_amount <= winner_amount:
            await interaction.response.send_message(f"Error: Bid amount must be greater than the previous.", ephemeral=True)
            return
        if self.bid_amount < (winner_amount + min_bid_increment):
            await interaction.response.send_message(f"Error: The minimum bidding increment is {min_bid_increment}.", ephemeral=True)
            return

        submit_bid_button_view = SubmitAmountButtonView(self.parent_modal, self.parent_view, self.bid_amount)
        await interaction.response.send_message(
            "",
            view=submit_bid_button_view,
            ephemeral=True
        )
        message = await interaction.original_response()
        submit_bid_button_view.message = message

class SubmitAmountButtonView(View):
    def __init__(self, parent_modal, parent_view, bid_amount, message=None):
        super().__init__()
        self.parent_modal = parent_modal
        self.parent_view = parent_view
        self.bid_amount = bid_amount
        self.message = message

    @button(label="Submit", style=ButtonStyle.success)
    async def submit_button(self, interaction: Interaction, button_: Button):
        self.parent_modal.auction_data.auction.bid(interaction.user, self.bid_amount)
        bids = sorted(self.parent_modal.auction_data.auction.bids, key=lambda x: x.amount, reverse=True)
        value_usr, value_bid = '', ''
        for i, b in enumerate(bids):
            a = int(b.amount) if b.amount.is_integer() else b.amount
            if i==0:
                value_usr += f'<@{b.author.id}> 🏆\n'
                value_bid += f'`{a}`\n'
            else:
                value_usr += f'<@{b.author.id}>\n'
                value_bid += f'`{a}`\n'

        new_embed = self.parent_modal.embed
        new_embed.set_field_at(-3, name="Bids", value='', inline=False)
        new_embed.set_field_at(-2, name="", value=value_usr, inline=True)
        new_embed.set_field_at(-1, name="", value=value_bid, inline=True)
        await self.parent_view.message.edit(embed=new_embed)
        await self.message.delete()

class BreakTieButton(ui.Button):
    def __init__(self, parent_modal, parent_view):
        super().__init__(label="Break tie", style=ButtonStyle.primary, disabled=True)
        self.parent_modal = parent_modal
        self.parent_view = parent_view

    async def callback(self, interaction: Interaction):
        auction_type = self.parent_modal.auction_data.auction_type_name.lower()

        await interaction.response.defer()

        value_usr = self.parent_modal.embed.fields[-2].value
        value_bid = self.parent_modal.embed.fields[-1].value
        if auction_type == 'roll':
            old_bids = self.parent_modal.auction_data.auction.bids
            old_winning_bids = self.parent_modal.auction_data.auction.winning_bids
            if len(old_winning_bids) >= 2:
                new_winning_bids, new_bids = self.parent_modal.auction_data.auction.break_tie()
                lines_usr = value_usr.split("\n")
                lines_bid = value_bid.split("\n")
                if not lines_usr[-1]: lines_usr = lines_usr[:-1]
                if not lines_bid[-1]: lines_bid = lines_bid[:-1]
                updated_lines_usr = []
                updated_lines_bid = []
                for line_usr, line_bid, old_b in zip(lines_usr, lines_bid, old_bids):
                    if old_b.author in old_winning_bids.authors:
                        line_usr = line_usr.replace('🏆', '')
                        for new_b in new_bids:
                            if new_b.author == old_b.author:
                                line_bid = f"{line_bid}, `{new_b.amount}`"
                                if new_b.author in new_winning_bids.authors:
                                    line_usr += f"🏆"
                    updated_lines_usr.append(lines_usr)
                    updated_lines_bid.append(lines_bid)
                value_usr = "\n".join(updated_lines_usr)
                value_bid = "\n".join(updated_lines_bid)

        new_embed = self.parent_modal.embed
        new_embed.set_field_at(-3, name="Bids", value='', inline=False)
        new_embed.set_field_at(-2, name="", value=value_usr, inline=True)
        new_embed.set_field_at(-1, name="", value=value_bid, inline=True)
        await self.parent_view.message.edit(embed=new_embed)


class DeleteButton(ui.Button):
    def __init__(self, parent_modal, parent_view):
        super().__init__(label="Delete Auction", style=ButtonStyle.secondary)
        self.parent_modal = parent_modal
        self.parent_view = parent_view

    async def callback(self, interaction: Interaction):
        if not interaction.user.id == self.parent_modal.author.id:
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
    def __init__(self, parent_modal, bid_button, break_tie_button, parent_view):
        super().__init__(label="Start Auction", style=ButtonStyle.primary)
        self.parent_modal = parent_modal
        self.bid_button = bid_button
        self.break_tie_button = break_tie_button
        self.parent_view = parent_view

    async def callback(self, interaction: Interaction):
        if not interaction.user.id == self.parent_modal.author.id:
            await interaction.response.send_message("You are not authorized to control this auction!", ephemeral=True)
            return

        self.break_tie_button.disabled = False if self.parent_modal.auction_data.auction_type_name.lower() == 'roll' else True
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