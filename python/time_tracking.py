from datetime import datetime
from user_xp import calculate_voice_xp, add_xp


def get_active_sessions(server, cursor, conn):
    active_users = {}
    rows = []

    # Get the active voice list
    for member in server.members:
        if member.voice and member.voice.channel:
            print(f"{member} is in {member.voice.channel} voice channel.")
            active_users[member.id] = member.name

    cursor.execute("SELECT user_id FROM VoiceActive")
    rows = cursor.fetchall()

    print("Removing any inactive sessions")
    for user in rows:
        if user[0] not in active_users.keys():
            update_time_stat(
                server,
                cursor,
                conn,
                user[0],
                heartbeat_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            )
            remove_active_session(user[0], conn, cursor)
            print(
                f"User {server.get_member(user[0])} - {user[0]}: Removed from VoiceActive table."
            )

    print("Adding any new sessions")
    for user in active_users:
        if user not in [row[0] for row in rows]:
            add_active_session(server.get_member(user), cursor, conn)
            print(f"User {active_users[user]} - {user}: Added to VoiceActive table.")


# Remove user sessions that are no longer active
def remove_active_session(member, conn, cursor):
    cursor.execute(
        """
        DELETE FROM VoiceActive
        WHERE user_id = %s
        """,
        (member,),
    )
    conn.commit()


# Add new active user sessions
def add_active_session(member, cursor, conn):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"{member} has joined {member.voice.channel} voice channel at {now}.")

    query = """INSERT INTO VoiceActive (user_id, channel_id, joined_time, last_heartbeat) 
                VALUES(%s, %s, %s, %s) ON DUPLICATE KEY UPDATE
                    channel_id = VALUES(channel_id),
                    last_heartbeat = VALUES(last_heartbeat);"""
    cursor.execute(query, (member.id, member.voice.channel.id, now, now))
    conn.commit()


def update_time_stat(server, cursor, conn, member, heartbeat_time=None):
    if heartbeat_time:
        left_time = heartbeat_time
    else:
        left_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # print(f"{member} has left {before.channel} voice channel at {left_time}.")
    query = """SELECT joined_time FROM VoiceActive WHERE user_id = %s;"""
    cursor.execute(query, (member,))
    result = cursor.fetchone()

    if result:
        joined_time = result[0]
        left_time = datetime.strptime(left_time, "%Y-%m-%d %H:%M:%S")
        time_in_voice = (left_time - joined_time).total_seconds()
        print(
            f"{server.get_member(member)} spent {time_in_voice} seconds in voice channel."
        )

        # Update the User's time in voice stats
        query = """INSERT INTO VoiceStats (user_id, date, time_seconds) 
               VALUES(%s, CURDATE(), %s) ON DUPLICATE KEY UPDATE
                time_seconds = time_seconds + VALUES(time_seconds);"""
        cursor.execute(query, (member, time_in_voice))
        conn.commit()

        xp = calculate_voice_xp(time_in_voice)
        levelup, prestigeup = add_xp(server.id, member, xp, cursor, conn)

        if levelup:
            print(f"{server.get_member(member)} leveled up!")
        if prestigeup:
            print(f"{server.get_member(member)} prestiged up!")

        # Delete the Active Voice session now that User disconnected
        cursor.execute(
            """
                DELETE FROM VoiceActive
                WHERE user_id = %s
            """,
            (member,),
        )

        conn.commit()


def start_session(guild_id, user_id, channel_id, cursor, conn):
    now = datetime.now().replace(microsecond=0)

    query = """INSERT IGNORE INTO voice_sessions
                   (guild_id, user_id, channel_id, joined_at, last_heartbeat)
               VALUES (%s, %s, %s, %s, %s);"""
    cursor.execute(query, (guild_id, user_id, channel_id, now, now))
    conn.commit()


def end_session(guild_id, user_id, cursor, conn, left_at=None):
    if left_at is None:
        left_at = datetime.now().replace(microsecond=0)

    # Find the open session
    query = """SELECT session_id, joined_at FROM voice_sessions
               WHERE guild_id = %s AND user_id = %s AND left_at IS NULL;"""
    cursor.execute(query, (guild_id, user_id))
    row = cursor.fetchone()
    if row is None:
        return False, False

    session_id, joined_at = row
    seconds = (left_at - joined_at).total_seconds()

    # Close it
    query = """UPDATE voice_sessions SET left_at = %s WHERE session_id = %s;"""
    cursor.execute(query, (left_at, session_id))

    # Pay the XP (add_xp also commits)
    xp = calculate_voice_xp(seconds)
    return add_xp(guild_id, user_id, xp, cursor, conn)


def move_session(guild_id, user_id, new_channel_id, cursor, conn):
    # Close the old channel's session and pay its XP
    result = end_session(guild_id, user_id, cursor, conn)

    # Open a session in the new channel
    start_session(guild_id, user_id, new_channel_id, cursor, conn)

    return result


def update_heartbeat(cursor, conn):
    now = datetime.now().replace(microsecond=0)
    query = """UPDATE voice_sessions SET last_heartbeat = %s WHERE left_at IS NULL;"""
    cursor.execute(query, (now,))
    conn.commit()


def recover_sessions(guild, cursor, conn):
    # Close sessions left open when the bot stopped
    query = """SELECT user_id, last_heartbeat FROM voice_sessions
               WHERE guild_id = %s AND left_at IS NULL;"""
    cursor.execute(query, (guild.id,))
    for user_id, last_heartbeat in cursor.fetchall():
        end_session(
            guild.id,
            user_id,
            cursor,
            conn,
            left_at=last_heartbeat.replace(microsecond=0),
        )

    # Open sessions for everyone in voice right now
    for member in guild.members:
        if member.voice and member.voice.channel and not member.bot:
            start_session(guild.id, member.id, member.voice.channel.id, cursor, conn)
