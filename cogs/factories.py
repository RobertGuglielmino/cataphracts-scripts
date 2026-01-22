import discord
from discord import app_commands
from discord.ext import commands, tasks
from datetime import datetime, timedelta

from config import STRONGHOLDS, FACTORIES_FILE
from utils.data_manager import load_data, save_data


async def stronghold_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    return [
        app_commands.Choice(name=stronghold, value=stronghold)
        for stronghold in STRONGHOLDS if current.lower() in stronghold.lower()
    ][:25]


class Factories(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_factories.start()
    
    def cog_unload(self):
        self.check_factories.cancel()
    
    @app_commands.command(name="factory", description="Start factory production")
    @app_commands.describe(stronghold="Start factory production")
    @app_commands.autocomplete(stronghold=stronghold_autocomplete)
    async def factory(self, interaction: discord.Interaction, stronghold: str):
        if stronghold not in STRONGHOLDS:
            await interaction.response.send_message(
                f"Invalid stronghold! Please choose from: {', '.join(STRONGHOLDS)}", 
                ephemeral=True
            )
            return
        
        completion_date = datetime.now() + timedelta(seconds=5)
        
        factories = load_data(FACTORIES_FILE)
        
        factory_data = {
            "stronghold": stronghold,
            "channel_id": interaction.channel_id,
            "guild_id": interaction.guild_id,
            "user_id": interaction.user.id,
            "started_at": datetime.now().isoformat(),
            "completes_at": completion_date.isoformat(),
            "completed": False
        }
        factories.append(factory_data)
        save_data(FACTORIES_FILE, factories)
        
        await interaction.response.send_message(
            f"**Factory started at {stronghold}!**\n"
            f"Production will be ready in 5 seconds ({completion_date.strftime('%Y-%m-%d')})", 
            ephemeral=True
        )
    
    @tasks.loop(seconds=10)
    async def check_factories(self):
        factories = load_data(FACTORIES_FILE)
        now = datetime.now()
        updated = False

        for factory in factories:
            if not factory["completed"]:
                completion_date = datetime.fromisoformat(factory["completes_at"])
                
                if now >= completion_date:
                    try:
                        channel = await self.bot.fetch_channel(factory["channel_id"])
                        if channel:
                            await channel.send(
                                f"**Factory Complete!**\n"
                                f"The production at **{factory['stronghold']}** is ready!\n"
                                f"<@{factory['user_id']}>"
                            )
                            factory["completed"] = True
                            updated = True
                    except Exception as e:
                        print(f"Error sending completion message: {e}")
        
        if updated:
            save_data(FACTORIES_FILE, factories)
    
    @check_factories.before_loop
    async def before_check_factories(self):
        await self.bot.wait_until_ready()
    
    @app_commands.command(name="check_factories", description="List all active factories")
    async def list_factories(self, interaction: discord.Interaction):
        factories = load_data(FACTORIES_FILE)
        active_factories = [f for f in factories if not f["completed"]]
        
        if not active_factories:
            await interaction.response.send_message("No active factories.", ephemeral=True)
            return

        embed = discord.Embed(title="Active Factories", color=discord.Color.blue())

        for factory in active_factories:
            completion_date = datetime.fromisoformat(factory["completes_at"])
            time_remaining = completion_date - datetime.now()
            days_remaining = time_remaining.days
            
            embed.add_field(
                name=factory["stronghold"],
                value=f"Completes in {days_remaining} days ({completion_date.strftime('%Y-%m-%d')})",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Factories(bot))