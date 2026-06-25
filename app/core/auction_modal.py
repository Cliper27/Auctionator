from typing import Optional
import logging

from discord import (
    Interaction,
    ui,
    Embed,
    TextStyle,
    Attachment,
    File,
    TextChannel,
    User,
    Member,
)
from discord.ext import commands
import discord.utils

from .auction_data import Auction
from .types import Roll, English, AuctionTypes
from .auction_buttons import (
    BidButton,
    BreakTieButton,
    AuctionControlButton,
    DeleteButton,
)
from ..i18n import LANGUAGE, get_translator


logger = logging.getLogger(__name__)


class AuctionModal(ui.Modal):
    def __init__(
        self,
        name: str,
        bot: commands.Bot,
        author: User | Member,
        auction_type: str,
        channel: TextChannel,
        language: LANGUAGE = LANGUAGE.EN,
        auction_params: Optional[dict] = None,
        image: Optional[Attachment] = None,
    ) -> None:
        self.language = language
        _ = get_translator(self.language).gettext
        super().__init__(title=_("Create Auction"))

        self.name = name
        self.bot = bot
        self.image = image
        self.author = author
        self.auction_type = auction_type
        self.auction_params = auction_params
        self.auction_data = None
        self.thumbnail_image = "gavel_icon.png"
        self.embed = None

        self.add_item(
            ui.TextInput(
                label=_("Auction URL (optional)"),
                required=False,
                placeholder=_("URL link"),
            )
        )
        self.add_item(
            ui.TextInput(
                label=_("Description (optional)"),
                required=False,
                style=TextStyle.paragraph,
                placeholder=_("Describe the item to be auctioned."),
            )
        )

        self.add_item(
            ui.TextInput(
                label=_("Channel to publish the auction"),
                placeholder=_("e.g. general"),
                default=channel.name,
                required=True,
            )
        )

    async def on_submit(self, interaction: Interaction) -> None:
        _ = get_translator(self.language).gettext
        url = self.children[0].value or None  # pyright: ignore[reportAttributeAccessIssue]
        description = self.children[1].value or None  # pyright: ignore[reportAttributeAccessIssue]
        channel_name = self.children[2].value or None  # pyright: ignore[reportAttributeAccessIssue]

        if not channel_name:
            await interaction.response.send_message(
                _("❌ You must specify a valid channel."), ephemeral=True
            )
            return

        if channel_name.startswith("#"):
            channel_name = channel_name[1:]

        if interaction.guild is None:
            logger.error("interaction.guild is None in AuctionModal")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        channel = discord.utils.get(interaction.guild.text_channels, name=channel_name)
        if not channel:
            await interaction.response.send_message(
                _("❌ Channel not found."), ephemeral=True
            )
            return

        if self.auction_params is None:
            logger.error("self.auction_params is None in AuctionModal")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        thumbnail_file = File(
            f"./resources/{self.thumbnail_image}", filename=self.thumbnail_image
        )

        self.embed = Embed(
            title=self.name,
            description=description or _("*No description provided.*"),
            color=0x583C2C,
        )
        self.embed.set_author(
            name=self.author.name,
            icon_url=self.author.avatar.url if self.author.avatar else None,
        )
        self.embed.set_thumbnail(url=f"attachment://{self.thumbnail_image}")

        if self.auction_type == AuctionTypes.ROLL.value:
            au = Roll(
                min_value=self.auction_params["min_value"],
                max_value=self.auction_params["max_value"],
                language=self.language,
            )
            self.embed.add_field(
                name=f"{self.auction_type} ({au.min_value} - {au.max_value})",
                value=au.description,
                inline=False,
            )
        elif self.auction_type == AuctionTypes.ENGLISH.value:
            au = English(
                min_bid_increment=self.auction_params["min_bid_increment"],
                starting_price=self.auction_params["starting_price"],
                language=self.language,
            )
            self.embed.add_field(
                name=f"{self.auction_type}", value=au.description, inline=False
            )
        if self.image:
            self.embed.set_image(url=self.image.url)
        if url:
            self.embed.add_field(name=_("URL"), value=url, inline=False)

        self.embed.add_field(name=_("Bids"), value=_("*No bids yet.*"), inline=False)
        self.embed.add_field(name="\u200b", value="", inline=True)
        self.embed.add_field(name="\u200b", value="", inline=True)

        self.auction_data = Auction(
            self.name,
            self.auction_type,
            self.auction_params,
            self.author,
            language=self.language,
            image=self.image,
            url=url,
            description=description,
        )
        auction_id = self.auction_data.auction.auction_id

        buttons_view = ui.View(timeout=None)
        buttons_view.add_item(
            BidButton(custom_id=f"bid_button:{auction_id}", language=self.language)
        )
        if self.auction_type == AuctionTypes.ROLL.value:
            buttons_view.add_item(
                BreakTieButton(
                    custom_id=f"break_tie_button:{auction_id}", language=self.language
                )
            )
        buttons_view.add_item(
            AuctionControlButton(
                custom_id=f"auction_control_button:{auction_id}", language=self.language
            )
        )
        buttons_view.add_item(
            DeleteButton(
                custom_id=f"delete_button:{auction_id}", language=self.language
            )
        )

        try:
            message = await channel.send(
                embed=self.embed, file=thumbnail_file, view=buttons_view
            )
            await interaction.response.send_message(
                _("✔ Message sent to <#%(channel_id)s>.") % {"channel_id": channel.id},
                ephemeral=True,
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                _("❌ I don't have permission to send messages to that channel."),
                ephemeral=True,
            )
            self.auction_data.delete()
            return

        self.auction_data.message = message
