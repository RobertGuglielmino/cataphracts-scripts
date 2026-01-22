import discord
from discord import app_commands
from discord.ext import commands, tasks
from datetime import datetime, timedelta

from config import STRONGHOLDS, MUSTERS_FILE
from utils.data_manager import load_data, save_data


async def stronghold_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    return [
        app_commands.Choice(name=stronghold, value=stronghold)
        for stronghold in STRONGHOLDS if current.lower() in stronghold.lower()
    ][:25]


class Musters(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_musters.start()
    
    def cog_unload(self):
        self.check_musters.cancel()
    
    @app_commands.command(name="muster", description="Call a muster at a stronghold")
    @app_commands.describe(stronghold="The stronghold to muster troops at")
    @app_commands.autocomplete(stronghold=stronghold_autocomplete)
    async def muster(self, interaction: discord.Interaction, stronghold: str):
        if stronghold not in STRONGHOLDS:
            await interaction.response.send_message(
                f"Invalid stronghold! Please choose from: {', '.join(STRONGHOLDS)}", 
                ephemeral=True
            )
            return
        
        completion_date = datetime.now() + timedelta(seconds=5)
        
        musters = load_data(MUSTERS_FILE)
        
        muster_data = {
            "stronghold": stronghold,
            "channel_id": interaction.channel_id,
            "guild_id": interaction.guild_id,
            "user_id": interaction.user.id,
            "started_at": datetime.now().isoformat(),
            "completes_at": completion_date.isoformat(),
            "completed": False
        }
        musters.append(muster_data)
        save_data(MUSTERS_FILE, musters)
        
        await interaction.response.send_message(
            f"**Muster called at {stronghold}!**\n"
            f"Troops will be ready in 30 days ({completion_date.strftime('%Y-%m-%d')})", 
            ephemeral=True
        )
    
    @tasks.loop(seconds=10)
    async def check_musters(self):
        musters = load_data(MUSTERS_FILE)
        now = datetime.now()
        updated = False
        
        for muster in musters:
            if not muster["completed"]:
                completion_date = datetime.fromisoformat(muster["completes_at"])
                
                if now >= completion_date:
                    try:
                        channel = await self.bot.fetch_channel(muster["channel_id"])
                        if channel:
                            await channel.send(
                                f"**Muster Complete!**\n"
                                f"The troops at **{muster['stronghold']}** are ready for battle!\n"
                                f"<@{muster['user_id']}>"
                            )
                            muster["completed"] = True
                            updated = True
                    except Exception as e:
                        print(f"Error sending completion message: {e}")
        
        if updated:
            save_data(MUSTERS_FILE, musters)
    
    @check_musters.before_loop
    async def before_check_musters(self):
        await self.bot.wait_until_ready()
    
    @app_commands.command(name="musters", description="List all active musters")
    async def list_musters(self, interaction: discord.Interaction):
        musters = load_data(MUSTERS_FILE)
        active_musters = [m for m in musters if not m["completed"]]
        
        if not active_musters:
            await interaction.response.send_message("No active musters.", ephemeral=True)
            return
        
        embed = discord.Embed(title="Active Musters", color=discord.Color.blue())
        
        for muster in active_musters:
            completion_date = datetime.fromisoformat(muster["completes_at"])
            time_remaining = completion_date - datetime.now()
            days_remaining = time_remaining.days
            
            embed.add_field(
                name=muster["stronghold"],
                value=f"Completes in {days_remaining} days ({completion_date.strftime('%Y-%m-%d')})",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Musters(bot))