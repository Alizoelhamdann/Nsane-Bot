import discord
import os
from dotenv import load_dotenv
from database.db_handler import setup_db

# Load Rahasia
load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

# Siapin Database
setup_db()

# Bikin Bot
bot = discord.Bot(intents=discord.Intents.default())

@bot.event
async def on_ready():
    print(f'🔥 Bot {bot.user} Aktif')

# Load semua file Cog dari folder cogs
cogs_list = [
    "cogs.vouch_cog",
    "cogs.admin_cog"
]

for cog in cogs_list:
    bot.load_extension(cog)

if __name__ == "__main__":
    if TOKEN:
        bot.run(TOKEN)
    else:
        print("Awas ngab, Token lu belom masuk di .env!")