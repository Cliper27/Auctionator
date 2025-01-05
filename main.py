import os
import logging
from typing import Final, Optional

from dotenv import load_dotenv
from discord import Intents, Interaction, Attachment
from discord.ext import commands

from auction_lib import SelectAuctionTypeView
from auction_lib import AuctionsList



load_dotenv()
TOKEN: Final[str] = os.getenv('DISCORD_TOKEN')
COMMAND_PREFIX: Final[str] = '!'

intents: Intents = Intents.default()
intents.message_content = True  # NOQA
bot: commands.Bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents)
auctions: AuctionsList = AuctionsList()


@bot.tree.command(name="create_auction",
                  description="Create a new auction. This does not start the auction.")
async def create(interaction: Interaction, *, auction_name: str, image: Optional[Attachment]=None) -> None:
    if auction_name in auctions.names:
        await interaction.response.send_message("Auction already exists.", ephemeral=True)
        return
    auction_generic_params = {'name' : auction_name,
                              'bot' : bot,
                              'author' : interaction.user.name,
                              'auction_list' : auctions,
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
    await interaction.response.send_message(f'{auctions}', ephemeral=True)



@bot.event
async def on_ready() -> None:
    await bot.tree.sync()
    print(f'{bot.user} is now running!')

def main() -> None:
    handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
    bot.run(token=TOKEN, log_handler=handler, log_level=logging.DEBUG)

if __name__ == '__main__':
    main()