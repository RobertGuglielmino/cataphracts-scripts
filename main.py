import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class MusterBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="/", intents=intents)
        
    async def setup_hook(self):
        # Load all cogs
        await self.load_extension('cogs.musters')
        await self.load_extension('cogs.factories')
        await self.load_extension('cogs.marches')
        
        # Sync commands to your guild
        guild_id = os.getenv('GUILD_ID', '351821690680115201')
        guild = discord.Object(id=int(guild_id))
        await self.tree.sync(guild=guild)
        
    async def on_ready(self):
        print(f'Logged in as {self.user} (ID: {self.user.id})')
        print('------')

def main():
    bot = MusterBot()
    
    # Get bot token from environment variable
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        raise ValueError("DISCORD_BOT_TOKEN not found in environment variables. Please set it in your .env file.")
    
    bot.run(token)

if __name__ == "__main__":
    main()