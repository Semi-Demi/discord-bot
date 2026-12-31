def count_message(guild_id, user_id, channel_id, cursor, conn):
    query = """INSERT INTO message_stats
                   (guild_id, user_id, channel_id, date, message_count)
               VALUES (%s, %s, %s, CURDATE(), 1)
               ON DUPLICATE KEY UPDATE message_count = message_count + 1;"""
    cursor.execute(query, (guild_id, user_id, channel_id))
    conn.commit()


def save_channels(guild, cursor, conn):
    query = """INSERT INTO channels (channel_id, guild_id, name)
               VALUES (%s, %s, %s)
               ON DUPLICATE KEY UPDATE name = VALUES(name);"""
    for channel in guild.channels:
        cursor.execute(query, (channel.id, guild.id, channel.name))
    conn.commit()
