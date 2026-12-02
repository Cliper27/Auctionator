import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler
from typing import Final

from discord import (
    Attachment,
    CategoryChannel,
    Embed,
    Forbidden,
    ForumChannel,
    Intents,
    Interaction,
    NotFound,
    app_commands,
    ui,
)
from discord.abc import PrivateChannel
from discord.ext import commands, tasks
from dotenv import load_dotenv

from src import __version__
from src.core import (
    AuctionControlButton,
    AuctionGenericParams,
    AuctionState,
    BidButton,
    BreakTieButton,
    DeleteButton,
    SelectAuctionTypeView,
    TieBreakableAuctionType,
    auction_type_registry,
)
from src.db import Database
from src.i18n import LANGUAGE, get_translator

logger = logging.getLogger(__name__)

load_dotenv()
TOKEN: Final[str] = os.getenv("DISCORD_TOKEN", "")
COMMAND_PREFIX: Final[str] = "/"

intents: Intents = Intents.default()
intents.message_content = False
bot: commands.Bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents)
language_choices = app_commands.choices(
    language=[
        app_commands.Choice(name="English", value=LANGUAGE.EN.value),
        app_commands.Choice(name="Spanish", value=LANGUAGE.ES.value),
        app_commands.Choice(name="Korean", value=LANGUAGE.KO.value),
    ]
)


def regenerate_buttons(auction: dict):
    language = LANGUAGE(auction["language"] or LANGUAGE.EN.value)
    auction_id = auction["id"]
    state = auction["state"]
    if auction["ends_at"] and (
        datetime.now() >= datetime.strptime(auction["ends_at"], "%Y-%m-%d %H:%M:%S")
    ):
        Database.close_auction(auction_id)
        state = AuctionState.CLOSED.value

    buttons_view = ui.View(timeout=None)
    buttons_view.add_item(
        BidButton(
            custom_id=f"bid_button:{auction_id}",
            start=AuctionState(state),
            language=language,
        )
    )
    plugin = auction_type_registry.get(auction["type"])
    if isinstance(plugin, TieBreakableAuctionType):
        buttons_view.add_item(
            BreakTieButton(
                custom_id=f"break_tie_button:{auction_id}", language=language
            )
        )
    buttons_view.add_item(
        AuctionControlButton(
            custom_id=f"auction_control_button:{auction_id}",
            start=AuctionState(state),
            language=language,
        )
    )
    buttons_view.add_item(
        DeleteButton(custom_id=f"delete_button:{auction_id}", language=language)
    )
    return buttons_view


@bot.tree.command(name="create_auction", description="Create a new auction.")
@language_choices
async def create(
    interaction: Interaction,
    *,
    auction_name: str,
    image: Attachment | None = None,
    language: LANGUAGE | None = None,
) -> None:
    lang = language or LANGUAGE.EN
    agp = AuctionGenericParams(
        name=auction_name,
        bot=bot,
        author=interaction.user,
        image=image,
        language=lang,
    )
    _ = get_translator(lang).gettext
    select_auction_type_view = SelectAuctionTypeView(agp)
    await interaction.response.send_message(
        _("Choose the type of auction:"), view=select_auction_type_view, ephemeral=True
    )
    message = await interaction.original_response()
    select_auction_type_view.message = message


@bot.tree.command(name="list_auctions", description="List all currently open auctions.")
@language_choices
async def list_(interaction: Interaction, language: LANGUAGE | None = None) -> None:
    lang = language or LANGUAGE.EN
    _ = get_translator(lang).gettext

    if interaction.guild is None:
        logger.error("interaction.guild is None in list command.")
        await interaction.response.send_message(
            _("Something went wrong!"), ephemeral=True
        )
        return

    result = Database.get_auctions_in_server(interaction.guild.id)
    if result is None:
        logger.error("result is None in command list_")
        await interaction.response.send_message(
            _("Something went wrong..."), ephemeral=True
        )
        return

    s = ""
    for au in result:
        msg_url = f"[{au['name']}]({au['message_url']})"
        s += f"**{msg_url}** \t `{au['state']}`\n"
    if not s:
        s = _("*There are no auctions at this moment.*")
    await interaction.response.send_message(s, ephemeral=True)


@bot.tree.command(name="help", description="Lists all available commands")
@language_choices
async def help_(interaction: Interaction, language: LANGUAGE | None = None) -> None:
    lang = language or LANGUAGE.EN
    _ = get_translator(lang).gettext

    embed = Embed(
        title=_("Hello there!"),
        color=0x583C2C,
        description=_(
            "I'm a bot that handles auctions. You can create an auction with the "
            "command ```/create_auction <auction_name> [image] [language]```. The "
            "resulting auction will have:\n"
            " - a `Bid` button,\n"
            " - a `Start/End auction` button to allow/disallow additional bids,\n"
            " - a `Delete auction` button,\n"
            " - and, depending on the type of auction, a `Break tie` button.\n"
        ),
    )
    value = ""
    for slash_cmd in bot.tree.walk_commands():
        if slash_cmd.name != "help":
            value += f" - `{slash_cmd.name}`: {slash_cmd.description}\n"
    embed.add_field(name=_("Commands"), value=value, inline=False)

    value = _("Currently, the supported auction types are:\n")
    for plugin in auction_type_registry.all():
        gd = plugin.generic_description(_).split("\n", 1)[0]
        value += f" - **{plugin.id}**: {gd}\n"
    embed.add_field(name=_("Auction types"), value=value, inline=False)
    embed.add_field(
        name=_("Community discord"), value="https://discord.gg/U5eCmu79wD", inline=False
    )
    embed.add_field(
        name=_("Donations :hearts:"), value="https://ko-fi.com/cliper27", inline=False
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)


# Task that runs in the background to check auctions
@tasks.loop(seconds=60)
async def check_auctions():
    expired_auctions = Database.get_expired_auctions()
    if expired_auctions is None:
        logger.error("expired_auctions is None check_auctions")
        return

    for auction_data in expired_auctions:
        auction_id = auction_data["auction"]["id"]
        author_id = auction_data["auction"]["author_id"]
        _ = get_translator(
            LANGUAGE(auction_data["auction"]["language"] or LANGUAGE.EN.value)
        ).gettext
        Database.close_auction(auction_id)

        channel = bot.get_channel(auction_data["message"]["channel_id"])
        if channel:
            try:
                message = await channel.fetch_message(  # pyright: ignore[reportAttributeAccessIssue]
                    auction_data["message"]["id"]
                )
                buttons_view = regenerate_buttons(auction_data["auction"])
                await message.edit(view=buttons_view)  # Reattach buttons
                bot.add_view(buttons_view)  # Register the view globally
            except NotFound:
                logger.exception(
                    f"Message {auction_data['message']['id']} not found, "
                    "auction might be lost."
                )
                Database.delete_auction_by_message_id(auction_data["message"]["id"])
            except Forbidden:
                logger.exception(
                    f"Cannot access message {auction_data['message']['id']}. "
                    "Permissions error."
                )
                Database.delete_auction_by_message_id(auction_data["message"]["id"])

        # Notify the auction owner
        author = await bot.fetch_user(author_id)
        if author:
            try:
                name = auction_data["auction"]["name"]
                url = auction_data["message"]["url"]
                msg_url = f"[{name}]({url})"
                await author.send(
                    _("Your auction **%(msg_url)s** has ended!") % {"msg_url": msg_url}
                )
            except Forbidden:
                logger.warning(f"Could not DM user {author_id}.")


@check_auctions.before_loop
async def before_check_auctions():
    await bot.wait_until_ready()


@bot.event
async def on_ready() -> None:
    await bot.tree.sync()
    print(f"{bot.user} v{__version__} is now running!")

    messages = Database.get_all_messages()
    if messages is None:
        logger.error("messages is None in on_ready")
        return

    auctions = Database.get_auctions_data_from_message_ids([m["id"] for m in messages])
    if auctions is None:
        logger.error("auctions is None in on_ready")
        return

    for m, au in zip(messages, auctions):
        channel = bot.get_channel(m["channel_id"])
        if not channel:
            continue

        if isinstance(channel, (ForumChannel, CategoryChannel, PrivateChannel)):
            logger.error("channel is ForumChannel, CategoryChannel or PrivateChannel")
            continue

        try:
            message = await channel.fetch_message(m["id"])
            buttons_view = regenerate_buttons(au)
            await message.edit(view=buttons_view)  # Reattach buttons
            bot.add_view(buttons_view)  # Register the view globally
        except NotFound:
            logger.exception(f"Message {m['id']} not found, auction might be lost.")
            Database.delete_auction_by_message_id(m["id"])
        except Forbidden:
            logger.exception(f"Cannot access message {m['id']}. Permissions error.")
            Database.delete_auction_by_message_id(m["id"])
    logger.info("Views restored after bot restart!")
    print("Views restored after bot restart!")

    check_auctions.start()


@bot.event
async def on_message_delete(message) -> None:
    if message.guild is None:
        return
    Database.delete_auction_by_message_id(message.id)


def main() -> None:
    os.makedirs("logs", exist_ok=True)
    handler = RotatingFileHandler(
        filename="logs/auctionator.log",
        encoding="utf-8",
        mode="a",
        maxBytes=5 * 1024 * 1024,
        backupCount=2,
    )
    bot.run(token=TOKEN, log_handler=handler, log_level=logging.INFO, root_logger=True)


if __name__ == "__main__":
    try:
        Database.connect("auctionator.db", check_same_thread=False)
        main()
    finally:
        Database.close()
