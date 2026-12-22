# RedBot setup

Music runs through Red's **Audio** cog with a **managed Lavalink node** inside the `redbot` container (`localhost:2333`). There's no separate Lavalink container. `!` stands for your `PREFIX`; `@RedBot help` always works.

## Discord app
- Use a separate app for dev (e.g. `Test_RedBot`).
- **Bot:** enable the Message Content and Server Members intents.
- **Invite:** scopes `bot` and `applications.commands`; permissions View Channels, Send Messages, Embed Links, Read Message History, Connect, Speak.
- `RedBot/.env`: `BOT_NAME`, `DISCORD_TOKEN`, `PREFIX`

## Start
```bash
docker compose up -d redbot                    # prod
docker compose --profile music up -d redbot    # dev
docker compose logs -f redbot
```

## Enable managed Lavalink
1. `!load audio`
2. `!llset info`: if only Host/Port/Password is shown, Audio is unmanaged, so run `!llset unmanaged` (it's a toggle)
3. `!reload audio` (first start downloads the jar, ~1–2 min)
4. `!play <song>` to test

**Optional, if YouTube fails:** `!llset config cipherserver` (`https://cipher.kikkia.dev/`) and `!llset ytauth setup` (refresh token, **DM only**). Check syntax with `!help <command>`, then `!reload audio`.

## Update
```bash
# test in dev first; back up; !unload audio if it's a security fix
docker compose build --no-cache redbot
docker compose up -d redbot
docker compose exec redbot redbot --version
```
Then `!load audio` and test. The Lavalink jar updates together with Red.

## Backup
The `redbot_data` volume holds all config, including the OAuth token, so treat backups as secrets.
```bash
docker run --rm -v discord-bot_redbot_data:/data -v "$PWD":/backup alpine \
  tar czf /backup/redbot-backup.tgz -C /data .
```

## Troubleshooting
| Symptom | Fix |
|---|---|
| No reply to commands | Check the intents and prefix, then the logs |
| `llset` not found | `!load audio` |
| "Connection to the Lavalink node has not yet been established" | Audio is unmanaged: toggle `!llset unmanaged`, then `!reload audio`. On first start, wait 1–2 min |
| YouTube tracks fail | Set the cipher server and ytauth |
| Containers still running after `down` | `docker compose --profile music down` |
