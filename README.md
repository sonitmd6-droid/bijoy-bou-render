# বিজয়ের বউ - Render Web Service (শুধু GitHub + Render)

Supabase ও Railway বাদ। শুধু GitHub + Render Free Web Service।

---

## ধাপ ১: Telegram Bot
1. @BotFather → `/newbot`
2. নাম: `বিজয়ের বউ`
3. Username: `bijoy_bou_bot`
4. Token কপি করো

## ধাপ ২: Groq API Key
1. https://console.groq.com
2. API Key তৈরি করে কপি করো

## ধাপ ৩: GitHub
1. New repository → নাম `bijoy-bou-render`
2. এই ফোল্ডারের সব ফাইল আপলোড করো

## ধাপ ৪: Render Web Service
1. https://render.com → Login with GitHub
2. **New +** → **Web Service**
3. তোমার `bijoy-bou-render` রিপো সিলেক্ট করো
4. সেটিংস:

- Name: `bijoy-bou`
- Region: Singapore
- Runtime: Python
- Build Command: `pip install -r requirements.txt`
- Start Command: `python bot.py`
- Instance Type: **Free**

5. Environment Variables যোগ করো:

```
TELEGRAM_BOT_TOKEN = তোমার বট টোকেন
AI_API_KEY = তোমার Groq API Key
AI_BASE_URL = https://api.groq.com/openai/v1
AI_MODEL = llama-3.3-70b-versatile
VOICE_NAME = bn-BD-NabanitaNeural
```

6. **Create Web Service** চাপো

Deploy শেষ হলে Render তোমাকে একটা URL দিবে (যেমন: `https://bijoy-bou.onrender.com`)

---

## টেস্ট
টেলিগ্রামে বটে `/start` দাও।
