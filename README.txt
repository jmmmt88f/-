RA7 TOP Telegram Bot

Files:
- main.py: Telegram bot source
- requirements.txt: Python dependencies

Setup:
1. Install dependencies: pip install -r requirements.txt
2. Set environment variables:
   BOT_TOKEN=your_telegram_bot_token
   OWNER_ID=your_numeric_telegram_user_id
3. Run: python main.py

Commands:
/start  Open the bot menu
/check  Audit locally saved account records and receive a TXT report
/stats  Same local audit summary
/adduser TELEGRAM_ID  Owner only
/removeuser TELEGRAM_ID  Owner only
/users  Owner only
/cancel  Cancel the pending menu action

The audit reads guest_accounts.json and accounts.json in the same folder.
It checks saved fields only; it does not verify whether an account is active
or whether a token is still valid. Reports never include passwords, tokens,
JWTs, or session keys.

Keep BOT_TOKEN private. Do not upload it to GitHub.
