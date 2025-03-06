import os
import logging
from logging.handlers import RotatingFileHandler
from typing import Final, Optional

from dotenv import load_dotenv
from discord import Intents, Interaction, Attachment, Embed, NotFound, ui
from discord.ext import commands

from auction_lib import SelectAuctionTypeView, ALLOWED_TYPES, BidButton, BreakTieButton, \
    AuctionControlButton, DeleteButton
from sqlite_db import Database

logger = logging.getLogger("auctionator")

load_dotenv()
TOKEN: Final[str] = os.getenv('DISCORD_TOKEN')
COMMAND_PREFIX: Final[str] = '/'
VERSION = "1.2"

intents: Intents = Intents.default()
intents.message_content = True  # NOQA
bot: commands.Bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents)


@bot.tree.command(name="create_auction",
                  description="Create a new auction.")
async def create(interaction: Interaction, *, auction_name: str, image: Optional[Attachment]=None) -> None:
    auction_generic_params = {'name' : auction_name,
                              'bot' : bot,
                              'author' : interaction.user,
                              'image' : image}
    select_auction_type_view = SelectAuctionTypeView(auction_generic_params)
    await interaction.response.send_message('Choose the type of auction:',
                                            view=select_auction_type_view,
                                            ephemeral=True)
    message = await interaction.original_response()
    select_auction_type_view.message = message

@bot.tree.command(name="list_auctions",
                  description="List all currently open auctions.")
async def list_(interaction: Interaction) -> None:
    result = Database.get_auctions_in_server(interaction.guild.id)
    s = ''
    for au in result:
        msg_url = f"[{au['name']}]({au['message_url']})"
        s += f"**{msg_url}** \t `{au['state']}`\n"
    if not s:
        s = '*There are no auctions at this moment.*'
    await interaction.response.send_message(s, ephemeral=True)


@bot.tree.command(name="help", description="Lists all available commands")
async def help_(interaction: Interaction):
    embed = Embed(title='Hello there!',
                  color=0x583c2c,
                  description="I'm a bot that handles auctions. "
                              "You can create an auction with the command "
                              "```/create_auction <aucton_name> <image(optional)>``` "
                              "The resulting auction will have:\n"
                              " - a `Bid` button,\n"
                              " - a `Start/End auction` button to allow/disallow additional bids,\n"
                              " - a `Delete auction` button,\n"
                              " - and, depending on the type of auction, a `Break tie` button.\n")
    value = ''
    for slash_command in bot.tree.walk_commands():
        if slash_command.name != 'help':
            value += f' - `{slash_command.name}`: {slash_command.description}\n'
    embed.add_field(name='Commands', value=value, inline=False)

    value = "Currently, the supported auction types are:\n"
    for k, v in ALLOWED_TYPES.items():
        value += f' - **{k}**: {v}\n'
    embed.add_field(name='Auction types', value=value, inline=False)
    embed.add_field(name="Community discord", value="https://discord.gg/U5eCmu79wD", inline=False)
    embed.add_field(name="Donate :hearts:", value="https://ko-fi.com/cliper27", inline=False)
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.event
async def on_ready() -> None:
    await bot.tree.sync()
    print(f'{bot.user} v{VERSION} is now running!')

    messages = Database.get_all_messages()
    auctions = Database.get_all_auction_ids_from_message_ids([m["id"] for m in messages])

    for m, au in zip(messages, auctions):
        channel = bot.get_channel(m["channel_id"])
        auction_id = au["id"]
        if channel:
            try:
                message = await channel.fetch_message(m["id"])

                buttons_view = ui.View(timeout=None)
                buttons_view.add_item(BidButton(custom_id=f"bid_button:{auction_id}", start=au["state"]))
                if au["type"] == 'roll':
                    buttons_view.add_item(BreakTieButton(custom_id=f"break_tie_button:{auction_id}"))
                buttons_view.add_item(AuctionControlButton(custom_id=f"auction_control_button:{auction_id}", start=au["state"]))
                buttons_view.add_item(DeleteButton(custom_id=f"delete_button:{auction_id}"))

                await message.edit(view=buttons_view)  # Reattach buttons
                bot.add_view(buttons_view)  # Register the view globally

            except NotFound:
                logger.exception(f"Message {m['id']} not found, auction might be lost.")

    logger.info("Views restored after bot restart!")

@bot.event
async def on_message_delete(message) -> None:
    if message.guild is None:
        return
    Database.delete_auction_by_message_id(message.id)

def main() -> None:
    handler = RotatingFileHandler(
        filename='logs/auctionator.log',
        encoding='utf-8',
        mode='a',
        maxBytes=5 * 1024 * 1024,
        backupCount=2
    )
    bot.run(
        token=TOKEN,
        log_handler=handler,
        log_level=logging.INFO,
        root_logger=True
    )

if __name__ == '__main__':
    try:
        Database.connect("auctionator.db", check_same_thread=False)
        main()
    finally:
        Database.close()
