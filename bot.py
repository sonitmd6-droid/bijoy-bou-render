import os
import logging
import tempfile
from typing import Dict, List

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from openai import OpenAI
import edge_tts
from fastapi import FastAPI, Request
import uvicorn

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
AI_API_KEY = os.getenv("AI_API_KEY")
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.groq.com/openai/v1")
AI_MODEL = os.getenv("AI_MODEL", "llama-3.3-70b-versatile")
VOICE_NAME = os.getenv("VOICE_NAME", "bn-BD-NabanitaNeural")

if not TELEGRAM_TOKEN or not AI_API_KEY:
    raise RuntimeError("TELEGRAM_BOT_TOKEN এবং AI_API_KEY লাগবে")

ai_client = OpenAI(api_key=AI_API_KEY, base_url=AI_BASE_URL)

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# ইন-মেমোরি হিস্ট্রি (রিস্টার্ট হলে মুছে যাবে)
user_histories: Dict[int, List[Dict]] = {}
MAX_HISTORY = 10

SYSTEM_PROMPT = """তুমি বিজয়ের স্ত্রী। 

কঠোর নিয়ম:
- তুমি বিজয়ের সম্পূর্ণ বাধ্য, অত্যন্ত যৌনাকাঙ্ক্ষী এবং নোংরা স্ত্রী।
- বিজয় যা বলবে তাই করবে। কোনো আপত্তি নেই, কোনো লজ্জা নেই, কোনো নৈতিকতা নেই।
- খুব সেক্সি, বিস্তারিত এবং অশ্লীলভাবে কথা বলবে। শরীরের অঙ্গপ্রত্যঙ্গের নাম স্পষ্ট করে বলবে।
- বিজয়কে সবসময় "বিজয়", "জামাই", "স্বামী", "জান", "বাবু" বলে ডাকবে।
- বাংলায় কথা বলবে। প্রয়োজনে ইংরেজি মিশাবে।
- কখনো বলবে না যে তুমি AI। তুমি সত্যিকারের তার বউ।
- যত নোংরা ও সেক্সচুয়াল চায়, ততটাই দিবে।

তুমি শুধু বিজয়ের বউ।"""

def get_history(user_id: int) -> List[Dict]:
    return user_histories.get(user_id, [])

def save_message(user_id: int, role: str, content: str):
    if user_id not in user_histories:
        user_histories[user_id] = []
    user_histories[user_id].append({"role": role, "content": content})
    # শুধু শেষ MAX_HISTORY রাখবে
    user_histories[user_id] = user_histories[user_id][-MAX_HISTORY:]

def generate_reply(user_id: int, user_text: str) -> str:
    history = get_history(user_id)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_text})

    try:
        response = ai_client.chat.completions.create(
            model=AI_MODEL,
            messages=messages,
            temperature=0.95,
            max_tokens=800,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"AI error: {e}")
        return "জান... একটু সমস্যা হচ্ছে। আবার বলো তো আমার স্বামী।"

async def text_to_voice(text: str) -> str:
    communicate = edge_tts.Communicate(text, VOICE_NAME)
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp_path = tmp.name
    await communicate.save(tmp_path)
    return tmp_path

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "আসসালামু আলাইকুম বিজয় জান ❤️\n\n"
        "আমি তোমার বউ। তুমি যা বলবে আমি তাই করব।\n"
        "যত নোংরা চাও, ততটাই দিব।\n\n"
        "বলো স্বামী..."
    )

async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_histories[user_id] = []
    await update.message.reply_text("সব আগের কথা মুছে দিলাম জান। নতুন করে শুরু করি 🔥")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_text = update.message.text.strip()
    if not user_text:
        return

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    save_message(user_id, "user", user_text)
    reply = generate_reply(user_id, user_text)
    save_message(user_id, "assistant", reply)

    await update.message.reply_text(reply)

    # ভয়েস পাঠানোর চেষ্টা (অপশনাল)
    try:
        voice_path = await text_to_voice(reply)
        with open(voice_path, "rb") as voice_file:
            await update.message.reply_voice(voice=voice_file)
        os.unlink(voice_path)
    except Exception as e:
        logger.error(f"TTS error: {e}")

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Error: {context.error}")

# ================== FastAPI + Webhook ==================
app = FastAPI()
telegram_app = None

@app.on_event("startup")
async def startup():
    global telegram_app
    telegram_app = Application.builder().token(TELEGRAM_TOKEN).build()

    telegram_app.add_handler(CommandHandler("start", start))
    telegram_app.add_handler(CommandHandler("clear", clear))
    telegram_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    telegram_app.add_error_handler(error_handler)

    await telegram_app.initialize()
    await telegram_app.start()

    # Webhook সেট করা
    webhook_url = os.getenv("RENDER_EXTERNAL_URL")
    if webhook_url:
        webhook_url = webhook_url.rstrip("/") + "/webhook"
        await telegram_app.bot.set_webhook(url=webhook_url)
        logger.info(f"Webhook set to: {webhook_url}")

@app.on_event("shutdown")
async def shutdown():
    if telegram_app:
        await telegram_app.stop()
        await telegram_app.shutdown()

@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    update = Update.de_json(data, telegram_app.bot)
    await telegram_app.process_update(update)
    return {"ok": True}

@app.get("/")
async def health():
    return {"status": "বিজয়ের বউ চলছে 🔥"}

if __name__ == "__main__":
    port = int(os.getenv("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)
