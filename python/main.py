from time import sleep, strftime
import discord
from discord.ext import commands, tasks
import logging
from dotenv import load_dotenv
import os
import mysql.connector
from datetime import datetime

from time_tracking import add_active_session, get_active_sessions, update_time_stat
from user_xp import calculate_total_xp, calculate_voice_xp, calculate_chat_xp, add_xp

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

        # Perform a DB sync to ensure all members are in the database
        for member in self.server.members:
            query = """INSERT IGNORE INTO Users (user_id, name, joined_date, xp, user_level, prestige, messages_sent) 
               VALUES(%s, %s, %s, %s, %s, %s, %s);"""

            self.cursor.execute(
                query, (member.id, member.name, member.joined_at, 0, 1, 0, 0)
            )
            self.conn.commit()

        get_active_sessions(self.server, self.cursor, self.conn)

        self.stats_command.start()
        self.time_heartbeat.start()

    @tasks.loop(minutes=1)
    async def time_heartbeat(self):
        print("Updating heartbeat")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute(""" UPDATE VoiceActive SET last_heartbeat = %s;""", (now,))
        self.conn.commit()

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
        total_users_channel = self.server.get_channel(1580726220251865110)
        await total_users_channel.edit(name=f"📊 | Users: {member_count - bots}")

        online_users_channel = self.server.get_channel(1580726220251865111)
        await online_users_channel.edit(name=f"🟢 | Online: {members_online}")

        bots_channel = self.server.get_channel(1580726220251865112)
        await bots_channel.edit(name=f"🤖 | Bots: {bots}")


bot = Bot()


@bot.command(name="xp")
async def check_xp(ctx):
    query = """SELECT xp FROM Users WHERE user_id = %s;"""
    bot.cursor.execute(query, (ctx.author.id,))
    result = bot.cursor.fetchone()

    if result:
        xp = result[0]
        await ctx.send(f"{ctx.author.mention}, you have {xp} XP!")
    else:
        await ctx.send(f"{ctx.author.mention}, you have 0 XP!")


@bot.command(name="level")
async def check_level(ctx):
    query = """SELECT user_level, prestige FROM Users WHERE user_id = %s;"""
    bot.cursor.execute(query, (ctx.author.id,))
    result = bot.cursor.fetchone()

    if result:
        level, prestige = result

    if level and prestige:
        await ctx.send(
            f"{ctx.author.mention}, you are Prestige {prestige} level {level}!"
        )
    elif level:
        await ctx.send(f"{ctx.author.mention}, you are at level {level}!")
    else:
        await ctx.send(f"{ctx.author.mention}, you are at level 1!")


# When someone joins the server
@bot.event
async def on_member_join(member):
    print(f"{member} has joined the server.")

    query = """INSERT IGNORE INTO Users (user_id, name, joined_date, xp, user_level, prestige, messages_sent) 
               VALUES(%s, %s, %s, %s, %s, %s, %s);"""

    bot.cursor.execute(query, (member.id, member.name, member.joined_at, 0, 1, 0, 0))
    bot.conn.commit()


@bot.event
async def on_voice_state_update(member, before, after):
    if before.channel is None and after.channel:
        add_active_session(member, bot.cursor, bot.conn)
    elif before.channel and after.channel is None:
        update_time_stat(bot.server, bot.cursor, bot.conn, member.id)


@bot.event
async def on_message(ctx):
    if ctx.author.bot:
        return
    xp = calculate_chat_xp()
    add_xp(ctx.author.id, xp, bot.cursor, bot.conn)
    await bot.process_commands(ctx)


bot.run(TOKEN, log_handler=handler, log_level=logging.DEBUG)
