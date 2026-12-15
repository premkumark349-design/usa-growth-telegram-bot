# USA Growth Guide Telegram Bot

## Environment variables (keep secrets out of GitHub)
- BOT_TOKEN: token from @BotFather
- ADMIN_ID: your numeric Telegram user ID (get it by messaging the bot /id)
- QR_FILE_ID: Telegram file_id of your payment QR photo

## Run locally
```bash
pip install -r requirements.txt
python bot.py
```

## Set up the payment QR
1. Deploy and start the bot with BOT_TOKEN and ADMIN_ID set.
2. Send your payment QR image to the bot from the admin account.
3. Reply to that image with /getqr.
4. Copy the returned file_id into the Render environment variable QR_FILE_ID and redeploy.

Payment screenshots are forwarded to ADMIN_ID for manual verification. The bot does not automatically verify payments.
