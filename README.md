# Niloy Telegram Bot

## Features
- Referral: a valid new referred user gives the inviter 3 credits once.
- Hologram: RED / GREEN / BLUE / YELLOW; each opens FF MAX and FF INDIA.
- Credits: referral link, contact admin (`@H4XNILOYR`), and personal balance.
- `/admin`: owner-only panel.
- `/addfile`: choose a colour, then FF MAX or FF INDIA; send the displayed command and upload a Telegram document.
- `/addcredits USER_ID AMOUNT` and `/removecredits USER_ID AMOUNT`.
- `/broadcast` then send a message to all users who have started the bot; `/broadcast your message` sends immediately. `/cancelbroadcast` cancels a pending broadcast.
- Each successfully delivered file costs 3 credits. If Telegram delivery fails, the 3 credits are refunded.
- Menu navigation edits the existing menu message instead of adding another menu message.

## Deploy to Vercel
1. Upload the files to a private GitHub repository and import it into Vercel.
2. Add these Environment Variables in Vercel:
   - `BOT_TOKEN`
   - `UPSTASH_REDIS_REST_URL`
   - `UPSTASH_REDIS_REST_TOKEN`
   - `OWNER_ID` (your Telegram user ID)
3. Deploy.
4. Visit `https://YOUR-PROJECT.vercel.app/set_webhook` once, or set the Telegram webhook manually to `https://YOUR-PROJECT.vercel.app/webhook`.
6. Send `/start` to the bot.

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
