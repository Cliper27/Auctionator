import logging
from datetime import datetime, timedelta

from discord import (
    ButtonStyle,
    CategoryChannel,
    ForumChannel,
    Interaction,
    InteractionMessage,
    NotFound,
    ui,
)
from discord.ui import Button, Modal, TextDisplay, TextInput, View

from ..db import Database
from ..i18n import LANGUAGE, get_translator
from .auction_registry import auction_type_registry
from .auction_types import TieBreakableAuctionType
from .generic_type import AuctionState

logger = logging.getLogger(__name__)


class BidButton(ui.Button):
    def __init__(
        self,
        custom_id: str | None = None,
        start: AuctionState = AuctionState.CLOSED,
        language: LANGUAGE = LANGUAGE.EN,
    ):
        self.language = language
        _ = get_translator(language).gettext
        super().__init__(
            label=_("Bid"),
            style=(
                ButtonStyle.success
                if start == AuctionState.OPEN
                else ButtonStyle.danger
            ),
            disabled=start != AuctionState.OPEN,
            custom_id=custom_id,
        )

    async def callback(self, interaction: Interaction):
        _ = get_translator(self.language).gettext
        if interaction.message is None:
            logger.error("interaction.message is None in BidButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_data = Database.get_auction_by_message_id(interaction.message.id)
        if auction_data is None:
            logger.error("auction_data is None in BidButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_type = auction_data["auction"]["type"]
        plugin = auction_type_registry.get(auction_type)
        await plugin.handle_bid(interaction, auction_data)


class BreakTieButton(ui.Button):
    def __init__(
        self, custom_id: str | None = None, language: LANGUAGE = LANGUAGE.EN
    ) -> None:
        self.language = language
        _ = get_translator(self.language).gettext
        super().__init__(
            label=_("Break tie"),
            style=ButtonStyle.primary,
            disabled=False,
            custom_id=custom_id,
        )

    async def callback(self, interaction: Interaction) -> None:
        _ = get_translator(self.language).gettext
        if interaction.message is None:
            logger.error("interaction.message is None in BreakTieButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_data = Database.get_auction_by_message_id(interaction.message.id)
        if auction_data is None:
            logger.error("auction_data is None in BreakTieButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_type = auction_data["auction"]["type"]
        plugin = auction_type_registry.get(auction_type)
        if not isinstance(plugin, TieBreakableAuctionType):
            logger.error(f"plugin '{auction_type}' does not support tie breaking")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        await plugin.break_tie(interaction, auction_data)


class DeleteButton(ui.Button):
    def __init__(
        self, custom_id: str | None = None, language: LANGUAGE = LANGUAGE.EN
    ) -> None:
        self.language = language
        _ = get_translator(self.language).gettext
        super().__init__(
            label=_("Delete Auction"), style=ButtonStyle.secondary, custom_id=custom_id
        )

    async def callback(self, interaction: Interaction):
        _ = get_translator(self.language).gettext
        if interaction.message is None:
            logger.error("interaction.message is None in DeleteButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_data = Database.get_auction_by_message_id(interaction.message.id)
        if auction_data is None:
            logger.error("auction_data is None in DeleteButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        author_id = auction_data["auction"]["author_id"]

        if interaction.guild is None:
            logger.error("interaction.guild is None in auction_buttons.DeleteButton")
            await interaction.response.send_message(
                _("[Error] Could not find server."), ephemeral=True
            )
            return

        owner_id = interaction.guild.owner_id
        if interaction.user.id not in [author_id, owner_id]:
            await interaction.response.send_message(
                _("You are not authorized to delete this auction!"), ephemeral=True
            )
            return

        confirm_view = ConfirmationView(auction_data, language=self.language)
        await interaction.response.send_message(
            _("This will permanently delete the auction. Are you sure?"),
            view=confirm_view,
            ephemeral=True,
        )
        message = await interaction.original_response()
        confirm_view.message = message


class ConfirmationView(View):
    def __init__(
        self, auction_data, message=None, language: LANGUAGE = LANGUAGE.EN
    ) -> None:
        super().__init__()
        self.language = language
        self.message = message
        self.auction_data = auction_data

        _ = get_translator(self.language).gettext

        self.yes_button = Button["ConfirmationView"](
            label=_("Yes, delete the auction!"),
            style=ButtonStyle.success,
        )
        self.yes_button.callback = self.yes_callback
        self.add_item(self.yes_button)

        self.no_button = Button["ConfirmationView"](
            label=_("No, not yet!"),
            style=ButtonStyle.danger,
        )
        self.no_button.callback = self.no_callback
        self.add_item(self.no_button)

    async def yes_callback(self, interaction: Interaction):
        _ = get_translator(self.language).gettext
        message_id = self.auction_data["auction"]["message_id"]
        channel = interaction.channel
        if channel is None:
            logger.error("channel is None in ConfirmationView.yes_button")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        if isinstance(channel, (ForumChannel, CategoryChannel)):
            logger.error("channel is ForumChannel or CategoryChannel")
            await interaction.response.send_message(
                _("Auctionator cannot be used in a Forum Channel or Category Channel"),
                ephemeral=True,
            )
            return

        try:
            message = await channel.fetch_message(message_id)
            Database.delete_auction_by_message_id(message_id)
            await message.delete()
            if self.message is not None:
                await self.message.delete()
            await interaction.response.send_message(
                _("Auction **%(auction_name)s** has been deleted!")
                % {"auction_name": self.auction_data["auction"]["name"]},
                ephemeral=False,
            )
        except NotFound:
            logger.exception("Auction message not found!")

    async def no_callback(self, interaction: Interaction):
        if self.message is not None:
            await self.message.delete()


class AuctionControlButton(ui.Button):
    def __init__(
        self,
        custom_id: str | None = None,
        start: AuctionState = AuctionState.CLOSED,
        language: LANGUAGE = LANGUAGE.EN,
    ):
        self.language = language
        _ = get_translator(self.language).gettext
        super().__init__(
            label=(
                _("End Auction") if start == AuctionState.OPEN else _("Start Auction")
            ),
            style=ButtonStyle.primary,
            custom_id=custom_id,
        )

    async def callback(self, interaction: Interaction) -> None:
        _ = get_translator(self.language).gettext
        if interaction.message is None:
            logger.error("interaction.message is None in AuctionControlButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_data = Database.get_auction_by_message_id(interaction.message.id)
        if auction_data is None:
            logger.error("auction_data is None in AuctionControlButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_id = auction_data["auction"]["id"]
        author_id = auction_data["auction"]["author_id"]
        auction_name = auction_data["auction"]["name"]

        if interaction.guild is None:
            logger.error(
                "interaction.guild is None in auction_buttons.AuctionControlButton"
            )
            await interaction.response.send_message(
                _("[Error] Could not find server."), ephemeral=True
            )
            return

        owner_id = interaction.guild.owner_id
        if interaction.user.id not in [author_id, owner_id]:
            await interaction.response.send_message(
                _("You are not authorized to control this auction!"), ephemeral=True
            )
            return

        if self.view is None:
            logger.error("self.view is None in AuctionControlButton")
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        if self.label == _("Start Auction"):
            await interaction.response.send_modal(
                AuctionDurationModal(self.view, auction_data, language=self.language)
            )
        else:
            bid_button = None
            for child in self.view.children:
                if "bid_button" in child.custom_id:
                    bid_button = child
                    break

            if bid_button:
                bid_button.disabled = True
                bid_button.style = ButtonStyle.danger
                self.label = _("Start Auction")
                Database.close_auction(auction_id)
                await interaction.response.send_message(
                    _("Auction **%(auction_name)s** has ended!")
                    % {"auction_name": auction_name},
                    ephemeral=False,
                )

                await interaction.message.edit(view=self.view)


class AuctionDurationModal(Modal):
    def __init__(
        self, parent_view: View, auction_data: dict, language: LANGUAGE = LANGUAGE.EN
    ):
        self.language = language
        _ = get_translator(self.language).gettext
        super().__init__(title=_("Duration"))

        self.parent_view = parent_view
        self.auction_data = auction_data
        self.days = 0
        self.hours = 0
        self.minutes = 0
        self.days_input: TextInput = TextInput(
            label=_("Days"), default="0", required=False
        )
        self.hours_input: TextInput = TextInput(
            label=_("Hours"), default="0", required=False
        )
        self.minutes_input: TextInput = TextInput(
            label=_("Minutes"), default="0", required=False
        )
        self.add_item(
            TextDisplay(
                _(
                    "**Leave all at `0` for manual control. Otherwise, you will be notified via a _Private Message_ when your auction ends.**"
                )
            )
        )
        self.add_item(self.days_input)
        self.add_item(self.hours_input)
        self.add_item(self.minutes_input)

    async def on_submit(self, interaction: Interaction):
        _ = get_translator(self.language).gettext
        try:
            self.days = int(self.days_input.value) if self.days_input.value else 0
            self.hours = int(self.hours_input.value) if self.hours_input.value else 0
            self.minutes = (
                int(self.minutes_input.value) if self.minutes_input.value else 0
            )
        except ValueError:
            logger.exception(
                "User did not enter a valid number in AuctionDurationModal.on_submit"
            )
            await interaction.response.send_message(
                _("Error: Please enter only integers."), ephemeral=True
            )
            return

        if self.days < 0 or self.hours < 0 or self.minutes < 0:
            logger.warning(
                f"Error: Negative values are not allowed: {self.days}d {self.hours}h {self.minutes}m"
            )
            await interaction.response.send_message(
                _("Error: Negative values are not allowed."), ephemeral=True
            )
            return

        submit_duration_button_view = SubmitDurationButtonView(
            interaction,
            self.parent_view,
            self.auction_data,
            self.days,
            self.hours,
            self.minutes,
            language=self.language,
        )
        await interaction.response.send_message(
            "", view=submit_duration_button_view, ephemeral=True
        )
        message = await interaction.original_response()
        submit_duration_button_view.message = message


class SubmitDurationButtonView(View):
    def __init__(
        self,
        prev_interaction: Interaction,
        parent_view: View,
        auction_data: dict,
        days: int,
        hours: int,
        minutes: int,
        language: LANGUAGE = LANGUAGE.EN,
        message: InteractionMessage | None = None,
    ):
        super().__init__()
        self.language = language
        self.prev_interaction = prev_interaction
        self.parent_view = parent_view
        self.message = message
        self.auction_data = auction_data
        self.days = days
        self.hours = hours
        self.minutes = minutes

        _ = get_translator(self.language).gettext

        self.submit_button = Button["SubmitDurationButtonView"](
            label=_("Submit"),
            style=ButtonStyle.success,
        )
        self.submit_button.callback = self.submit_callback
        self.add_item(self.submit_button)

    async def submit_callback(self, interaction: Interaction):
        _ = get_translator(self.language).gettext
        if self.prev_interaction.message is None:
            logger.error(
                "self.prev_interaction.message is None in SubmitDurationButtonView.submit_button"
            )
            await interaction.response.send_message(
                _("Something went wrong..."), ephemeral=True
            )
            return

        auction_id = self.auction_data["auction"]["id"]
        auction_name = self.auction_data["auction"]["name"]
        new_embed = self.prev_interaction.message.embeds[0]
        if self.days == 0 and self.hours == 0 and self.minutes == 0:
            Database.insert_end_time(auction_id, None)
        else:
            end_date = calc_end_date(self.days, self.hours, self.minutes)
            Database.insert_end_time(auction_id, end_date)

            value = new_embed.fields[-4].value
            if value is None:
                value = ""

            if _("Auction ends at :date:") not in value:
                value += _("\nAuction ends at :date: <t:%(end_date)d:f>") % {
                    "end_date": int(end_date.timestamp())
                }
            else:
                temp_ = ls[-1] if (ls := value.split("\n"))[-1] else ls[-2]
                value = value.replace(
                    temp_,
                    _("\nAuction ends at :date: <t:%(end_date)d:f>")
                    % {"end_date": int(end_date.timestamp())},
                )
            new_embed.set_field_at(
                -4, name=new_embed.fields[-4].name, value=value, inline=False
            )

        bid_button: Button | None = None
        auction_control_button: Button | None = None
        for child in self.parent_view.children:
            if not isinstance(child, Button):
                continue
            if (
                custom_id := getattr(child, "custom_id", None)
            ) and "bid_button" in custom_id:
                bid_button = child
            if (
                custom_id := getattr(child, "custom_id", None)
            ) and "auction_control_button" in custom_id:
                auction_control_button = child

            if bid_button and auction_control_button:
                break

        if bid_button and auction_control_button:
            if bid_button.disabled:
                bid_button.disabled = False
                bid_button.style = ButtonStyle.success
                auction_control_button.label = _("End Auction")
                Database.open_auction(auction_id)
                await interaction.response.send_message(
                    _("Auction **%(auction_name)s** has started!")
                    % {"auction_name": auction_name},
                    ephemeral=False,
                )
            else:
                bid_button.disabled = True
                bid_button.style = ButtonStyle.danger
                auction_control_button.label = _("Start Auction")
                Database.close_auction(auction_id)
                await interaction.response.send_message(
                    _("Auction **%(auction_name)s** has ended!")
                    % {"auction_name": auction_name},
                    ephemeral=False,
                )

            new_embed.set_thumbnail(url="attachment://gavel_icon.png")
            await self.prev_interaction.message.edit(
                embed=new_embed, view=self.parent_view
            )
        else:
            logger.warning("bid_button or auction_control_button not found!")

        if self.message is not None:
            await self.message.delete()


def calc_end_date(days: int, hours: int, minutes: int) -> datetime:
    now = datetime.now()
    difference = timedelta(days=days, hours=hours, minutes=minutes)
    return now + difference
