import os
import logging
from logging.handlers import RotatingFileHandler
from typing import Final, Optional

from dotenv import load_dotenv
from discord import Intents, Interaction, Attachment, Embed
from discord.ext import commands

from auction_lib import SelectAuctionTypeView, AuctionsList, ALLOWED_TYPES



load_dotenv()
TOKEN: Final[str] = os.getenv('DISCORD_TOKEN')
COMMAND_PREFIX: Final[str] = '/'

intents: Intents = Intents.default()
intents.message_content = True  # NOQA
bot: commands.Bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents)
auctions: dict[str, AuctionsList] = {}


@bot.tree.command(name="create_auction",
                  description="Create a new auction.")
async def create(interaction: Interaction, *, auction_name: str, image: Optional[Attachment]=None) -> None:
    gid = str(interaction.guild.id)
    if gid not in auctions:
        auctions[gid] = AuctionsList()

    if auction_name in auctions[gid].names:
        await interaction.response.send_message("Auction already exists.", ephemeral=True)
        return
    auction_generic_params = {'name' : auction_name,
                              'bot' : bot,
                              'author' : interaction.user,
                              'auction_list' : auctions[gid],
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
    gid = str(interaction.guild.id)
    if gid not in auctions:
        auctions[gid] = AuctionsList()
    await interaction.response.send_message(f'{auctions[gid]}', ephemeral=True)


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
    print(f'{bot.user} is now running!')

@bot.event
async def on_message_delete(message) -> None:
    if message.guild is None:
        return
    gid = str(message.guild.id)
    if gid not in auctions:
        return
    if message not in auctions[gid].messages:
        return
    idx = auctions[gid].messages.index(message)
    auctions[gid].delete_auction(auctions[gid].auctions[idx])


def main() -> None:
    handler = RotatingFileHandler(filename='logs/auctionator.log',
                                          encoding='utf-8',
                                          mode='a',
                                          maxBytes=5 * 1024 * 1024,
                                          backupCount=2)
    bot.run(token=TOKEN, log_handler=handler, log_level=logging.INFO, root_logger=True)

if __name__ == '__main__':
    main()
