import os
import logging
from threading import Thread
from flask import Flask
from telegram import Update, ParseMode, BotCommand, error
from telegram.ext import Updater, CommandHandler, CallbackContext

# --- Configuration ---
# Your Telegram ID to access admin commands.
ADMIN_ID = 7562968631
# File to store user IDs for the broadcast feature.
USER_FILE = "user_ids.txt"

# --- Logging Setup ---
# Provides detailed information in the Replit console for easy debugging.
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Web Server Setup ---
# Keeps the bot alive on Replit and provides a public URL.
app = Flask('')

@app.route('/')
def home():
    """Provides a simple response to confirm the bot is running."""
    return "✅ What Wrong 64 Bot is alive!"

def run_web_server():
    """Starts the Flask web server in a separate thread."""
    app.run(host='0.0.0.0', port=8080)

# --- Bot Helper Functions ---

def load_user_ids():
    """
    Loads user IDs from the storage file.
    Returns a set of integers for efficient lookups.
    """
    if not os.path.exists(USER_FILE):
        return set()
    try:
        with open(USER_FILE, "r") as f:
            # Read non-empty lines and convert them to integers.
            return {int(line.strip()) for line in f if line.strip()}
    except (IOError, ValueError) as e:
        logger.error(f"Error loading user IDs from {USER_FILE}: {e}")
        return set()

def save_user_id(user_id: int):
    """
    Saves a new user ID to the storage file if it's not already present.
    Uses 'a+' to read and then append, preventing duplicates safely.
    """
    try:
        with open(USER_FILE, "a+") as f:
            f.seek(0) # Go to the start of the file to read
            existing_ids = {int(line.strip()) for line in f if line.strip()}
            if user_id not in existing_ids:
                f.write(f"{user_id}\n")
    except (IOError, ValueError) as e:
        logger.error(f"Error saving user ID {user_id} to {USER_FILE}: {e}")

# --- Command Handlers ---

def start(update: Update, context: CallbackContext) -> None:
    """
    Handles the /start command. Greets the user, saves their ID,
    and displays their Telegram ID in a copyable format.
    """
    user = update.effective_user
    save_user_id(user.id)

    # Redesigned message for beauty and function.
    # The ID is in a `code` block, which Telegram makes tappable to copy.
    message = (
        f"🎉 *Welcome, {user.first_name}\\!* 🎉\n\n"
        f"You are now successfully connected to the *What Wrong 64 Bot*\\.\n\n"
        f"Here is your personal Telegram ID\\. You can tap on it to copy it instantly\\.\n\n"
        f"🆔 *Your Telegram ID:*\n`{user.id}`\n\n"
        f"Stay tuned for updates\\! You can type `/help` anytime to see what I can do\\."
    )
    update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN_V2)

def help_command(update: Update, context: CallbackContext) -> None:
    """
    Handles the /help command. Provides a clear list of commands.
    Shows additional admin commands if the user is the admin.
    """
    user_id = update.effective_user.id
    help_text = (
        "🆘 *Help & Commands*\n\n"
        "Here's a list of available commands:\n\n"
        "⚪️ `/start` \\- Connect to the bot and view your ID\\.\n"
        "⚪️ `/help` \\- Display this help message\\."
    )
    if user_id == ADMIN_ID:
        help_text += (
            "\n\n*Admin Panel:*\n"
            "🔴 `/broadcast <message>` \\- Send a message to all users\\.\n"
            "🔴 `/users` \\- See the total number of registered users\\."
        )
    update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN_V2)

def broadcast(update: Update, context: CallbackContext) -> None:
    """
    Handles the /broadcast command (Admin only).
    Sends a message to all users and reports the outcome.
    """
    if update.effective_user.id != ADMIN_ID:
        update.message.reply_text("⛔️ *Access Denied* \\- This command is for the admin only\\.", parse_mode=ParseMode.MARKDOWN_V2)
        return
    if not context.args:
        update.message.reply_text("⚠️ *Invalid Usage*\\! Please provide a message\\.\n\n*Example:* `/broadcast Hello everyone`", parse_mode=ParseMode.MARKDOWN_V2)
        return

    broadcast_message = ' '.join(context.args)
    user_ids = load_user_ids()
    if not user_ids:
        update.message.reply_text("Looks like there are no users to broadcast to yet\\.", parse_mode=ParseMode.MARKDOWN_V2)
        return

    logger.info(f"Admin broadcasting to {len(user_ids)} users.")
    update.message.reply_text(f"🚀 Starting broadcast to *{len(user_ids)}* users\\.\\.\\.", parse_mode=ParseMode.MARKDOWN_V2)

    success_count, fail_count = 0, 0
    for uid in user_ids:
        try:
            context.bot.send_message(chat_id=uid, text=broadcast_message)
            success_count += 1
        except (error.BadRequest, error.Unauthorized) as e:
            logger.warning(f"Failed to send to {uid}: {e}. User may have blocked the bot.")
            fail_count += 1
        except Exception as e:
            logger.error(f"An unexpected error occurred sending to {uid}: {e}")
            fail_count += 1

    result_message = (
        f"📊 *Broadcast Report*\n\n"
        f"✅ Messages Sent: *{success_count}*\n"
        f"❌ Failures \\(Blocked/Invalid\\): *{fail_count}*"
    )
    update.message.reply_text(result_message, parse_mode=ParseMode.MARKDOWN_V2)

def users_command(update: Update, context: CallbackContext) -> None:
    """
    Handles the /users command (Admin only). Displays the total user count.
    """
    if update.effective_user.id != ADMIN_ID:
        update.message.reply_text("⛔️ *Access Denied* \\- This command is for the admin only\\.", parse_mode=ParseMode.MARKDOWN_V2)
        return
    user_count = len(load_user_ids())
    message = f"👥 *Total Registered Users: {user_count}*"
    update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN_V2)

def error_handler(update: object, context: CallbackContext) -> None:
    """
    Global error handler. Logs all uncaught exceptions to prevent crashes.
    """
    logger.error(msg="An exception occurred while handling an update:", exc_info=context.error)

# --- Bot Initialization ---

def set_bot_commands(updater: Updater):
    """Sets the bot's command list that appears when typing '/'."""
    commands = [
        BotCommand("start", "▶️ Connect & see your ID"),
        BotCommand("help", "❓ See available commands")
    ]
    updater.bot.set_my_commands(commands)

def main() -> None:
    """Main function to start the web server and the bot."""
    token = os.getenv("TELEGRAM_TOKEN")
    if not token:
        logger.critical("FATAL: TELEGRAM_TOKEN environment variable not set in Replit Secrets.")
        return

    web_thread = Thread(target=run_web_server)
    web_thread.daemon = True
    web_thread.start()

    updater = Updater(token, use_context=True)
    dispatcher = updater.dispatcher
    set_bot_commands(updater)

    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(CommandHandler("help", help_command))
    dispatcher.add_handler(CommandHandler("broadcast", broadcast))
    dispatcher.add_handler(CommandHandler("users", users_command))
    dispatcher.add_error_handler(error_handler)

    updater.start_polling()
    logger.info("Bot has started successfully and is now polling.")
    updater.idle()

if __name__ == '__main__':
    main()

