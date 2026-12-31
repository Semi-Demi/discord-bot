from time import sleep, strftime
import discord
from discord.ext import commands, tasks
import logging
from dotenv import load_dotenv
import os
import mysql.connector
from datetime import datetime

from time_tracking import (
    start_session,
    end_session,
    move_session,
    update_heartbeat,
    recover_sessions,
)
from user_xp import (
    calculate_total_xp,
    calculate_voice_xp,
    calculate_chat_xp,
    add_xp,
    get_total_xp,
    level_from_total,
)
from members import add_member

from message_stats import count_message, save_channels

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
# handler = logging.FileHandler(filename="audit-bot.log", encoding="utf-8", mode="a")
handler = logging.StreamHandler()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.voice_states = True
intents.presences = True


class Bot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)
        self.dj_bot = None
        self.server = None
        self.spam_cancelled = False
        self.conn = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_BOT_USER"),
            password=os.getenv("DB_BOT_PASSWORD"),
            database=os.getenv("DB_NAME"),
        )
        self.cursor = self.conn.cursor()

    async def on_ready(self):
        print(f"Logged in as {self.user}")

        # Register every server the bot is in
        for guild in self.guilds:
            self.cursor.execute(
                "INSERT IGNORE INTO guild_config (guild_id) VALUES (%s)", (guild.id,)
            )
        self.conn.commit()

        # Initialize server and DJ bot reference
        self.server = self.guilds[0]
        member = self.server.get_member(int(os.getenv("DJ_USER_ID")))

        # Make sure every member is in the database
        for member in self.server.members:
            add_member(member, self.cursor, self.conn)

        recover_sessions(self.server, self.cursor, self.conn)
        save_channels(self.server, self.cursor, self.conn)

        self.stats_command.start()
        self.time_heartbeat.start()

    @tasks.loop(minutes=1)
    async def time_heartbeat(self):
        update_heartbeat(self.cursor, self.conn)

    @tasks.loop(minutes=5)
    async def stats_command(self):
        print("Updating stats command")
        member_count = self.server.member_count
        members_online = 0
        bots = 0

        for member in self.server.members:
            if member.status != discord.Status.offline and not member.bot:
                members_online += 1
            elif member.bot:
                bots += 1
        total_users_channel = self.server.get_channel(int(os.getenv("USERS_CHANNEL")))
        await total_users_channel.edit(name=f"📊 | Users: {member_count - bots}")

        online_users_channel = self.server.get_channel(int(os.getenv("ONLINE_CHANNEL")))
        await online_users_channel.edit(name=f"🟢 | Online: {members_online}")

        bots_channel = self.server.get_channel(int(os.getenv("BOT_CHANNEL")))
        await bots_channel.edit(name=f"🤖 | Bots: {bots}")


bot = Bot()


@bot.command(name="xp")
async def check_xp(ctx):
    total_xp = get_total_xp(ctx.guild.id, ctx.author.id, bot.cursor)
    prestige, level, level_xp = level_from_total(total_xp)
    await ctx.send(
        f"{ctx.author.mention}, you have {level_xp} XP in this level ({total_xp} total)!"
    )


@bot.command(name="level")
async def check_level(ctx):
    total_xp = get_total_xp(ctx.guild.id, ctx.author.id, bot.cursor)
    prestige, level, level_xp = level_from_total(total_xp)
    if prestige:
        await ctx.send(
            f"{ctx.author.mention}, you are Prestige {prestige} level {level}!"
        )
    else:
        await ctx.send(f"{ctx.author.mention}, you are at level {level}!")


# When someone joins the server
@bot.event
async def on_member_join(member):
    print(f"{member} has joined the server.")
    add_member(member, bot.cursor, bot.conn)


@bot.event
async def on_voice_state_update(member, before, after):
    if member.bot:
        return

    if before.channel is None and after.channel:
        start_session(
            member.guild.id, member.id, after.channel.id, bot.cursor, bot.conn
        )
    elif before.channel and after.channel is None:
        end_session(member.guild.id, member.id, bot.cursor, bot.conn)
    elif before.channel != after.channel:
        move_session(member.guild.id, member.id, after.channel.id, bot.cursor, bot.conn)


@bot.event
async def on_message(ctx):
    if ctx.author.bot or ctx.guild is None:
        return
    xp = calculate_chat_xp()
    add_xp(ctx.guild.id, ctx.author.id, xp, bot.cursor, bot.conn)
    count_message(ctx.guild.id, ctx.author.id, ctx.channel.id, bot.cursor, bot.conn)
    await bot.process_commands(ctx)


bot.run(TOKEN, log_handler=handler, log_level=logging.DEBUG)
