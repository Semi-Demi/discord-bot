XP_RATE_VOICE = 100  # XP per minute of voice activity
XP_RATE_CHAT = 50  # XP per message sent
MAX_LEVEL = 80
MAX_PRESTIGE = 10
XP_INCREASE_RATE = 0.01
XP_PER_LEVEL = 1.2


def calculate_voice_xp(seconds):
    return int(seconds // 10) * XP_RATE_VOICE


def calculate_chat_xp():
    return XP_RATE_CHAT


def xp_needed(level, prestige):
    return int((level / XP_INCREASE_RATE) ** XP_PER_LEVEL) * (1 + prestige * 0.10)


def level_from_total(total_xp):
    remaining = total_xp * 10  # tenths of XP

    for prestige in range(MAX_PRESTIGE + 1):
        for level in range(1, MAX_LEVEL + 1):
            cost = int((level / XP_INCREASE_RATE) ** XP_PER_LEVEL) * (10 + prestige)
            if remaining < cost:
                return prestige, level, remaining // 10
            remaining -= cost
    return MAX_PRESTIGE, MAX_LEVEL, 0


def calculate_total_xp():
    total_xp = 0
    for p in range(MAX_PRESTIGE + 1):
        print(f"\nCalculating XP for prestige {p}...")
        for l in range(1, MAX_LEVEL + 1):
            total_xp += xp_needed(l, p)
            print(f"Level {l} requires {xp_needed(l, p)} XP")
    print(f"\nTotal XP needed for all levels and prestiges: {total_xp}")


def add_xp(guild_id, user_id, xp, cursor, conn):
    query = """UPDATE guild_members
               SET total_xp = total_xp + %s
               WHERE guild_id = %s AND user_id = %s;"""
    cursor.execute(query, (xp, guild_id, user_id))

    query = (
        """SELECT total_xp FROM guild_members WHERE guild_id = %s AND user_id = %s;"""
    )
    cursor.execute(query, (guild_id, user_id))
    row = cursor.fetchone()
    conn.commit()

    if row is None:
        print(f"No guild_members row for user {user_id} in guild {guild_id}")
        return False, False

    new_total_xp = row[0]

    previous_total_xp = new_total_xp - xp

    previous_prestige, previous_level, _ = level_from_total(previous_total_xp)
    new_prestige, new_level, _ = level_from_total(new_total_xp)

    prestigeup = new_prestige > previous_prestige
    levelup = prestigeup or new_level > previous_level
    return levelup, prestigeup


def get_total_xp(guild_id, user_id, cursor):
    query = (
        """SELECT total_xp FROM guild_members WHERE guild_id = %s AND user_id = %s;"""
    )
    cursor.execute(query, (guild_id, user_id))
    row = cursor.fetchone()
    return row[0] if row else 0
