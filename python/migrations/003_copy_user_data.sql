-- Copies data from the old tables into the per-server tables. Old tables are left unchanged.
INSERT INTO users (user_id, name)
SELECT user_id, name FROM Users;

-- total_xp = cost of every finished level + current xp. Costs match xp_needed() in user_xp.py.
INSERT INTO guild_members (guild_id, user_id, joined_at, total_xp)
WITH level_costs AS (
    SELECT p.seq AS prestige, l.seq AS level,
           CAST(FLOOR(POW(l.seq * 100, 1.2)) AS DECIMAL(12,0)) * (1 + p.seq * 0.10) AS cost
    FROM seq_0_to_10 p JOIN seq_1_to_80 l
)
SELECT (SELECT guild_id FROM guild_config),
       u.user_id,
       u.joined_date,
       CEIL(COALESCE(SUM(c.cost), 0)) + u.xp
FROM Users u
LEFT JOIN level_costs c
    ON c.prestige < u.prestige
    OR (c.prestige = u.prestige AND c.level < u.user_level)
GROUP BY u.user_id, u.joined_date, u.prestige, u.user_level, u.xp;