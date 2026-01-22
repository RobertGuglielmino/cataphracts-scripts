import discord
from discord import app_commands
from discord.ext import commands, tasks
from datetime import datetime, timedelta

from config import MARCH_FILE
from utils.data_manager import load_data, save_data


class Marches(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_marches.start()
    
    def cog_unload(self):
        self.check_marches.cancel()
    
    @commands.Cog.listener()
    async def on_reaction_add(self, reaction, user):
        # Ignore bot's own reactions
        if user.bot:
            return
        
        # Check if reaction is a green checkmark
        if str(reaction.emoji) == "✅":
            marches = load_data(MARCH_FILE)
            updated = False
            
            for march in marches[:]:  # Use slice to avoid modification during iteration
                # Check if this reaction is on a march message
                if march.get("message_id") == reaction.message.id:
                    try:
                        await reaction.message.channel.send(
                            f"**March Complete!**\n"
                            f"The march to **{march['destination']}** has been completed!\n"
                            f"<@{march['user_id']}>"
                        )
                        # Remove the march from the list
                        marches.remove(march)
                        updated = True
                        break
                    except Exception as e:
                        print(f"Error completing march: {e}")
            
            if updated:
                save_data(MARCH_FILE, marches)
    
    @app_commands.command(name="march", description="Set up a march timer")
    @app_commands.describe(destination="The location to march to")
    async def march(self, interaction: discord.Interaction, destination: str, notes: str = ""):
        completion_date = datetime.now() + timedelta(days=1)
        
        marches = load_data(MARCH_FILE)
        
        march_data = {
            "destination": destination,
            "channel_id": interaction.channel_id,
            "channel_name": interaction.channel.name,
            "notes": notes,
            "guild_id": interaction.guild_id,
            "user_id": interaction.user.id,
            "started_at": datetime.now().isoformat(),
            "completes_at": completion_date.isoformat()
        }
        marches.append(march_data)
        save_data(MARCH_FILE, marches)
        
        await interaction.response.send_message(
            f"March started towards **{destination}**.\n", 
            ephemeral=True
        )
    
    @tasks.loop(seconds=10)
    async def check_marches(self):
        marches = load_data(MARCH_FILE)
       
        for march in marches:
            try:
                channel = await self.bot.fetch_channel(march["channel_id"])
                if channel:
                    message = await channel.send(
                        f"**{march['channel_name']}** - March - Destination: **{march['destination']}**"
                    )
                    # Add checkmark reaction
                    await message.add_reaction("✅")
                    
                    # Store message ID for tracking
                    march["message_id"] = message.id
                    
            except Exception as e:
                print(f"Error sending march status: {e}")
        
        save_data(MARCH_FILE, marches)
    
    @check_marches.before_loop
    async def before_check_marches(self):
        await self.bot.wait_until_ready()
    
    @app_commands.command(name="check_marches", description="List all active marches")
    async def list_marches(self, interaction: discord.Interaction):
        marches = load_data(MARCH_FILE)
        
        if not marches:
            await interaction.response.send_message("No active marches.", ephemeral=True)
            return

        embed = discord.Embed(title="Active Marches", color=discord.Color.blue())

        for march in marches:
            completion_date = datetime.fromisoformat(march["completes_at"])
            time_remaining = completion_date - datetime.now()
            days_remaining = time_remaining.days
            
            embed.add_field(
                name=march["destination"],
                value=f"Completes in {days_remaining} days ({completion_date.strftime('%Y-%m-%d')})",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Marches(bot))