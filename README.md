<p align="center">
  <h3 align="center">Auctionator</h3>
</p>
<p align="center">
  <img src="https://github.com/user-attachments/assets/934c2d4f-fa1b-4564-a85f-1d903bc56ff9" alt="Auctionator" width="200"/>
</p>

<p align="center">
  <a href="https://discord.gg/Jc458MtF"><img src="https://img.shields.io/badge/Discord-support-purple?logo=discord&logoColor=white&label=discord" alt="Discord link"/></a>
</p>

# Description
Discord bot to handle auctions.

https://top.gg/bot/1324056756950925332

https://discordbotlist.com/bots/auctionator

# Self-hosting
To host the bot yourself, follow these steps:

### 1. Install the python
The [python](https://www.python.org/) version is defined in [`.python-version`](https://github.com/Cliper27/Auctionator/blob/main/.python-version)


### 2. Install dependencies
```sh
uv sync
```

### 3. Create the database
```sh
uv run create_schema.py
```
or use `just`:
```sh
just create
```

### 4. Compile transaltions
```sh
uv run compile_translations.py
```
or use `just`:
```sh
just compile
```

### 5. Use your discord token
- Create a `.env` file with this content: `DISCORD_TOKEN=your_token`
