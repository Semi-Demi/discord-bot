-- Daily message counts and channel names. No message text is stored.
CREATE TABLE channels (
    channel_id BIGINT UNSIGNED NOT NULL,
    guild_id   BIGINT UNSIGNED NOT NULL,
    name       VARCHAR(255) NOT NULL,
    PRIMARY KEY (channel_id),
    FOREIGN KEY (guild_id) REFERENCES guild_config(guild_id)
);

CREATE TABLE message_stats (
    guild_id      BIGINT UNSIGNED NOT NULL,
    user_id       BIGINT UNSIGNED NOT NULL,
    channel_id    BIGINT UNSIGNED NOT NULL,
    date          DATE NOT NULL,
    message_count INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id, channel_id, date),
    FOREIGN KEY (guild_id) REFERENCES guild_config(guild_id),
    FOREIGN KEY (user_id)  REFERENCES users(user_id)
);