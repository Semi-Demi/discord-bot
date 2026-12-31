def add_member(member, cursor, conn):
    # Add the member to the users table
    query = """INSERT INTO users (user_id, name)
               VALUES (%s, %s)
               ON DUPLICATE KEY UPDATE name = VALUES(name);"""
    cursor.execute(query, (member.id, member.name))
    # Add the member to the guild_members table
    query = """INSERT IGNORE INTO guild_members (guild_id, user_id, joined_at)
               VALUES (%s, %s, %s);"""
    cursor.execute(query, (member.guild.id, member.id, member.joined_at))

    conn.commit()
