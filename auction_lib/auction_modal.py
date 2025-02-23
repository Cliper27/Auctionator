from typing import Optional

from discord import Interaction, ui, Embed, TextStyle, Attachment, File
from discord.ext import commands

from . import English
from .auction_data import Auction
from .auction_types import Roll
from .auction_buttons import BidButton, BreakTieButton, AuctionControlButton, DeleteButton


class AuctionModal(ui.Modal, title="Create Auction"):
    def __init__(self, name: str,
                 bot: commands.Bot,
                 author: Interaction.user,
                 auction_type: str,
                 auction_params: dict = None,
                 image: Optional[Attachment]=None) -> None:
        super().__init__()
        self.name = name
        self.bot = bot
        self.image = image
        self.author = author
        self.auction_type = auction_type
        self.auction_params = auction_params
        self.auction_data = None
        self.thumbnail_image = 'gavel_icon.png'
        self.embed = None

        self.add_item(ui.TextInput(label="Auction URL (optional)",
                                   required=False,
                                   placeholder='URL link'))
        self.add_item(ui.TextInput(label="Description (optional)",
                                   required=False,
                                   style=TextStyle.paragraph,
                                   placeholder='Describe the item to be auctioned.'))

    async def on_submit(self, interaction: Interaction) -> None:
        image = self.image
        url = self.children[0].value or None
        description = self.children[1].value or None
        thumbnail_file = File(f"./resources/{self.thumbnail_image}", filename=self.thumbnail_image)

        self.embed = Embed(title=f'{self.name}',
                           description=f"{description or '*No description provided.*'}",
                           color=0x583c2c)
        self.embed.set_author(name=self.author.name, icon_url=self.author.avatar.url)
        self.embed.set_thumbnail(url=f'attachment://{self.thumbnail_image}')

        if self.auction_type == 'roll':
            self.embed.add_field(name=f"{self.auction_type} {self.auction_params['min_value']} - {self.auction_params['max_value']}",
                            value=Roll.description.replace('min_value', f"{self.auction_params['min_value']}")
                                                  .replace('max_value', f"{self.auction_params['max_value']}"),
                            inline=False)
        elif self.auction_type == 'english':
            self.embed.add_field(name=f"{self.auction_type} (increment of {self.auction_params['min_bid_increment']})",
                            value=English.description.replace('min_bid_increment', f"{self.auction_params['min_bid_increment']}") +
                                 f"\nStarting price: {self.auction_params['starting_price']}",
                            inline=False)
        if image:
            self.embed.set_image(url=self.image.url)
        if url:
            self.embed.add_field(name="URL", value=url, inline=False)

        self.embed.add_field(name='Bids', value='*No bids yet.*', inline=False)
        self.embed.add_field(name='\u200B', value='', inline=True)
        self.embed.add_field(name='\u200B', value='', inline=True)

        self.auction_data = Auction(self.name,
                                    self.auction_type,
                                    self.auction_params,
                                    self.author,
                                    image=image,
                                    url=url,
                                    description=description)
        auction_id = self.auction_data.auction.auction_id

        buttons_view = ui.View(timeout=None)
        buttons_view.add_item(BidButton(custom_id=f"bid_button:{auction_id}"))
        buttons_view.add_item(BreakTieButton(custom_id=f"break_tie_button:{auction_id}"))
        buttons_view.add_item(AuctionControlButton(custom_id=f"auction_control_button:{auction_id}"))
        buttons_view.add_item(DeleteButton(custom_id=f"delete_button:{auction_id}"))

        await interaction.response.send_message(embed=self.embed, file=thumbnail_file, view=buttons_view)
        message = await interaction.original_response()
        self.auction_data.message = message









