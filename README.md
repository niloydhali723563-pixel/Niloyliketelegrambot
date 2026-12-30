# Niloy Telegram Bot

## Features
- `/start`: first-time users receive 10 credits and see the main menu. The start message warns that delivered files are automatically deleted after five minutes.
- Referral: a valid new referred user gives the inviter 3 credits once.
- Hologram: RED / GREEN / BLUE / YELLOW; each opens FF MAX and FF INDIA.
- Credits: referral link, contact admin (`@H4XNILOYR`), and personal balance.
- `/admin`: owner-only panel.
- `/addfile`: choose a colour, then FF MAX or FF INDIA; send the displayed command and upload a Telegram document.
- `/addcredits USER_ID AMOUNT` and `/removecredits USER_ID AMOUNT`.
- `/broadcast` then send a message to all users who have started the bot; `/broadcast your message` also works. `/cancelbroadcast` cancels a pending broadcast.
- Each successfully delivered file costs 3 credits; failed deliveries are refunded.
- Menu navigation edits the existing menu message instead of adding another menu message.
- Delivered file messages are queued for automatic deletion after 300 seconds. The original file stored by the bot is not deleted.

## Deploy to Vercel
1. Upload the files to a private GitHub repository and import it into Vercel.
2. Add these Environment Variables in Vercel:
   - `BOT_TOKEN`
   - `UPSTASH_REDIS_REST_URL`
   - `UPSTASH_REDIS_REST_TOKEN`
   - `OWNER_ID` (your Telegram user ID)
   - `CRON_SECRET` (a long random secret used to protect the cleanup endpoint)
3. Deploy.
4. Visit `https://YOUR-PROJECT.vercel.app/set_webhook` once, or set the Telegram webhook manually to `https://YOUR-PROJECT.vercel.app/webhook`.
5. Send `/start` to the bot.

## Automatic file deletion
Vercel Cron calls `/cleanup` once per minute. The endpoint checks the `CRON_SECRET` authorization header and deletes delivered Telegram document messages once they are at least five minutes old. The uploaded source documents remain stored by Telegram and their file IDs remain in Upstash.

The deployment platform must support a once-per-minute cron schedule for five-minute deletion to work reliably. If the hosting plan does not run minute-level cron jobs, upgrade or use a scheduler that can call `/cleanup` every minute. The actual deletion can occur shortly after the five-minute mark depending on cron timing.

## Admin file upload
`/addfile` → choose colour → choose FF MAX or FF INDIA → send the displayed `/addfile...` command → upload the file as a Telegram document.

Commands:
- `/addfileredffmax`, `/addfileredffindia`
- `/addfilegreenffmax`, `/addfilegreenffindia`
- `/addfileblueffmax`, `/addfileblueffindia`
- `/addfileyellowffmax`, `/addfileyellowffindia`

Use `/cancelupload` to cancel a pending upload.

## Security
- Never commit real bot or database credentials. Configure all secrets as environment variables.
- `/admin`, file uploads, and credit management are restricted to `OWNER_ID`.
- Keep the GitHub repository private.
- Telegram inline keyboard buttons do not support custom background colours.
