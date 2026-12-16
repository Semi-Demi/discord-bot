-- Adds the per-server tables. Existing tables are left unchanged.
CREATE TABLE guild_config (
    guild_id                BIGINT UNSIGNED NOT NULL,
    total_users_channel_id  BIGINT UNSIGNED NULL,
    online_users_channel_id BIGINT UNSIGNED NULL,
    bots_channel_id         BIGINT UNSIGNED NULL,
    alert_channel_id        BIGINT UNSIGNED NULL,
    PRIMARY KEY (guild_id)
);

CREATE TABLE users (
    user_id BIGINT UNSIGNED NOT NULL,
    name    VARCHAR(255) NOT NULL,
    PRIMARY KEY (user_id)
);

CREATE TABLE guild_members (
    guild_id  BIGINT UNSIGNED NOT NULL,
    user_id   BIGINT UNSIGNED NOT NULL,
    joined_at DATETIME NULL,
    total_xp  BIGINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id),
    FOREIGN KEY (guild_id) REFERENCES guild_config(guild_id),
    FOREIGN KEY (user_id)  REFERENCES users(user_id)
);

CREATE TABLE voice_sessions (
    session_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    guild_id   BIGINT UNSIGNED NOT NULL,
    user_id    BIGINT UNSIGNED NOT NULL,
    channel_id BIGINT UNSIGNED NOT NULL,
    joined_at DATETIME NOT NULL,
    left_at   DATETIME NULL,
    last_heartbeat DATETIME NOT NULL,
    -- 1 while the session is open, NULL once closed, so only open sessions must be unique
    is_active TINYINT AS (IF(left_at IS NULL, 1, NULL)) PERSISTENT,
    PRIMARY KEY (session_id),
    UNIQUE KEY uq_one_active (guild_id, user_id, is_active),
    INDEX idx_guild_joined_at (guild_id, joined_at),
    FOREIGN KEY (guild_id) REFERENCES guild_config(guild_id),
    FOREIGN KEY (user_id)  REFERENCES users(user_id)
);
