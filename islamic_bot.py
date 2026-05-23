"""
☪️  Islomiy AI Telegram Bot
    - Namoz vaqtlari (Aladhan API orqali)
    - Islomiy oylar ma'lumoti
    - Duolar
    - Claude AI bilan erkin islomiy suhbat
Ishlatish: pip install python-telegram-bot anthropic requests
           python islamic_bot.py
"""

import logging
import requests
import anthropic
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ══════════════════════════════════════════════════════════
#  SOZLAMALAR  —  Bularni o'zgartiring!
# ══════════════════════════════════════════════════════════
TELEGRAM_TOKEN = "SIZNING_BOT_TOKENINGIZ"     # @BotFather dan oling
ANTHROPIC_KEY  = "SIZNING_ANTHROPIC_KEYINGIZ" # console.anthropic.com
SHAHAR         = "Tashkent"                   # Shaharingizni yozing
MAMLAKAT       = "UZ"                         # Davlat kodi

# ══════════════════════════════════════════════════════════
#  ISLOMIY MA'LUMOTLAR
# ══════════════════════════════════════════════════════════

ISLOMIY_OYLAR = {
    1:  "🌙 Muharram — Hijriy yilning birinchi oyi. Muhim kun: Ashura (10-Muharram).",
    2:  "🌙 Safar — Ikkinchi oy. Payg'ambar ﷺ kasallanib vafot etgan oy.",
    3:  "🌙 Rabi ul-Avval — Payg'ambar Muhammad ﷺ tavallud topgan oy (12-Rabi ul-Avval).",
    4:  "🌙 Rabi ul-Oxir — To'rtinchi oy.",
    5:  "🌙 Jumad ul-Ula — Beshinchi oy.",
    6:  "🌙 Jumad ul-Oxira — Oltinchi oy.",
    7:  "🌙 Rajab — Muborak oylardan biri. Me'roj kechasi (27-Rajab).",
    8:  "🌙 Sha'bon — Ramadonga tayyorgarlik oyi. Baro'at kechasi (15-Sha'bon).",
    9:  "🌙 Ramazon — Ro'za oyi! Qur'on nozil bo'lgan muborak oy. Laylatul Qadr — eng muborak kecha.",
    10: "🌙 Shavvol — Ramazon ro'zasidan keyin 6 kun sunnat ro'za tutiladi. Hayit oyi!",
    11: "🌙 Zul-Qa'da — Haj oldi oyi. Urush harom oylardan biri.",
    12: "🌙 Zul-Hijja — Haj oyi! Qurbon hayiti (10-Zul-Hijja). Arafa kuni (9-Zul-Hijja).",
}

DUOLAR = {
    "uyqu": (
        "🤲 *Uxlashdan oldin duo:*\n\n"
        "بِاسْمِكَ اللّٰهُمَّ أَمُوتُ وَأَحْيَا\n\n"
        "_Bismika Allahumma amutu wa ahya_\n\n"
        "Maʼnosi: \"Allohim, Sening isming bilan o'laman va yashaman.\""
    ),
    "uyg'onish": (
        "🤲 *Uyg'onganda duo:*\n\n"
        "اَلْحَمْدُ لِلّٰهِ الَّذِي أَحْيَانَا بَعْدَ مَا أَمَاتَنَا وَإِلَيْهِ النُّشُورُ\n\n"
        "_Alhamdulillahil-laziy ahyana ba'da ma amatana wa ilayhin-nushur_\n\n"
        "Maʼnosi: \"Bizni o'ldirganidan so'ng tiriltirgan Allohga hamd bo'lsin, qaytish Unga!\""
    ),
    "taom": (
        "🤲 *Taom yeyishdan oldin:*\n\n"
        "بِسْمِ اللّٰهِ وَعَلَى بَرَكَةِ اللّٰهِ\n\n"
        "_Bismillahi wa 'ala barakatillah_\n\n"
        "Maʼnosi: \"Alloh nomi va Uning barakasi bilan.\""
    ),
    "taom_keyin": (
        "🤲 *Taomdan keyin:*\n\n"
        "اَلْحَمْدُ لِلّٰهِ الَّذِي أَطْعَمَنِي هَذَا وَرَزَقَنِيهِ\n\n"
        "_Alhamdulillahil-laziy at'amani haza wa razaqaniyh_\n\n"
        "Maʼnosi: \"Menga bu rizqni yedirgan va bergan Allohga hamd bo'lsin.\""
    ),
    "safar": (
        "🤲 *Safarга chiqishda:*\n\n"
        "سُبْحَانَ الَّذِي سَخَّرَ لَنَا هَذَا وَمَا كُنَّا لَهُ مُقْرِنِينَ وَإِنَّا إِلَى رَبِّنَا لَمُنْقَلِبُونَ\n\n"
        "_Subhanal-laziy sakhkhara lana haza wa ma kunna lahu muqrinina wa inna ila Rabbina lamunqalibun_\n\n"
        "Maʼnosi: \"Buni bizga bo'ysundirgan, bo'lmasak biz unga qodir emasedik, Alloh pok. Biz, albatta, Rabbimizga qaytuvchimiz.\""
    ),
    "istighfar": (
        "🤲 *Istig'for:*\n\n"
        "أَسْتَغْفِرُ اللّٰهَ الْعَظِيمَ الَّذِي لَا إِلٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ وَأَتُوبُ إِلَيْهِ\n\n"
        "_Astaghfirullahal-'Azim, allazi la ilaha illa Huwal-Hayyul-Qayyumu wa atubu ilayh_\n\n"
        "Maʼnosi: \"Men ulug' Allohdan mag'firat so'rayman, Undan o'zga iloh yo'q, U Tirik va Qayumdir, men Unga tavba qilaman.\""
    ),
}

NAMOZ_VAQTLARI_NOMI = {
    "Fajr":    "🌅 Bomdod",
    "Sunrise": "☀️ Quyosh chiqishi",
    "Dhuhr":   "🕛 Peshin",
    "Asr":     "🌤 Asr",
    "Maghrib": "🌇 Shom",
    "Isha":    "🌙 Xufton",
}

# ══════════════════════════════════════════════════════════
#  YORDAMCHI FUNKSIYALAR
# ══════════════════════════════════════════════════════════

def namoz_vaqtlarini_ol(shahar: str, mamlakat: str) -> str:
    try:
        url = f"http://api.aladhan.com/v1/timingsByCity?city={shahar}&country={mamlakat}&method=3"
        r = requests.get(url, timeout=10)
        data = r.json()["data"]["timings"]
        sana = r.json()["data"]["date"]["readable"]
        hijriy = r.json()["data"]["date"]["hijri"]
        hijriy_sana = f"{hijriy['day']} {hijriy['month']['en']} {hijriy['year']}"

        matn = f"🕌 *Namoz vaqtlari — {shahar}*\n"
        matn += f"📅 {sana} | 🌙 {hijriy_sana}\n\n"
        for kalit, nom in NAMOZ_VAQTLARI_NOMI.items():
            if kalit in data:
                matn += f"{nom}: *{data[kalit]}*\n"
        return matn
    except Exception:
        return "❌ Namoz vaqtlarini olishda xatolik. Internet aloqasini tekshiring."


def islomiy_oy_malumot() -> str:
    bugun = datetime.now()
    # Taxminiy hijriy oy (oddiy hisob, aniq emas — API ishlatilsa yaxshi)
    try:
        url = f"http://api.aladhan.com/v1/timingsByCity?city={SHAHAR}&country={MAMLAKAT}&method=3"
        r = requests.get(url, timeout=8)
        hijriy = r.json()["data"]["date"]["hijri"]
        oy_raqam = int(hijriy["month"]["number"])
        oy_nomi  = hijriy["month"]["en"]
        yil      = hijriy["year"]
        matn = f"🌙 *Hozirgi Islomiy Oy*\n\n"
        matn += f"📆 {hijriy['day']} {oy_nomi} {yil} H.\n\n"
        matn += ISLOMIY_OYLAR.get(oy_raqam, "Ma'lumot topilmadi.")
        return matn
    except Exception:
        return "❌ Islomiy oy ma'lumotini olishda xatolik."


# ══════════════════════════════════════════════════════════
#  TELEGRAM HANDLERLAR
# ══════════════════════════════════════════════════════════

logging.basicConfig(level=logging.INFO)
ai_client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
user_histories: dict[int, list[dict]] = {}

TUGMALAR = [
    ["🕌 Namoz vaqtlari", "🌙 Islomiy oy"],
    ["🤲 Duolar", "📖 Islom haqida"],
    ["🔄 Tarixni tozala"],
]


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_histories[update.effective_user.id] = []
    markup = ReplyKeyboardMarkup(TUGMALAR, resize_keyboard=True)
    await update.message.reply_text(
        "☪️ *Assalamu alaykum wa rahmatullohi wa barakatuh!*\n\n"
        "Men sizga Islom haqida ma'lumot beruvchi AI yordamchiman.\n\n"
        "Quyidagi tugmalardan foydalaning yoki istalgan savolingizni yozing 👇",
        parse_mode="Markdown",
        reply_markup=markup,
    )


async def xabar_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid  = update.effective_user.id
    matn = update.message.text.strip()

    # Maxsus tugmalar
    if matn == "🕌 Namoz vaqtlari":
        await update.message.reply_text(namoz_vaqtlarini_ol(SHAHAR, MAMLAKAT), parse_mode="Markdown")
        return

    if matn == "🌙 Islomiy oy":
        await update.message.reply_text(islomiy_oy_malumot(), parse_mode="Markdown")
        return

    if matn == "🤲 Duolar":
        javob = "🤲 *Qaysi duo kerak?*\n\n"
        for kalit in DUOLAR:
            javob += f"• `{kalit}` — {kalit.replace('_', ' ').capitalize()} duosi\n"
        javob += "\nMasalan: *uyqu* deb yozing"
        await update.message.reply_text(javob, parse_mode="Markdown")
        return

    if matn == "🔄 Tarixni tozala":
        user_histories[uid] = []
        await update.message.reply_text("✅ Suhbat tarixi tozalandi. Yangi suhbat boshlashingiz mumkin!")
        return

    if matn == "📖 Islom haqida":
        await update.message.reply_text(
            "📖 *Islom — tinchlik va taslimiyat dini*\n\n"
            "Islomning 5 rukni:\n"
            "1️⃣ Kalima shahodat\n"
            "2️⃣ Namoz (5 vaqt)\n"
            "3️⃣ Ro'za (Ramazon)\n"
            "4️⃣ Zakot\n"
            "5️⃣ Haj\n\n"
            "Savolingizni yozing, men javob beraman! 😊",
            parse_mode="Markdown",
        )
        return

    # Dua so'rovi
    kalit_qidir = matn.lower().replace(" ", "_")
    if kalit_qidir in DUOLAR:
        await update.message.reply_text(DUOLAR[kalit_qidir], parse_mode="Markdown")
        return

    # AI suhbat
    if uid not in user_histories:
        user_histories[uid] = []

    user_histories[uid].append({"role": "user", "content": matn})

    # Tarixni 20 xabar bilan chekla
    if len(user_histories[uid]) > 20:
        user_histories[uid] = user_histories[uid][-20:]

    await ctx.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        javob_obj = ai_client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            system=(
                "Siz islomiy bilimga ega do'stona AI yordamchisiz. "
                "Faqat o'zbek tilida javob bering. "
                "Islomiy odobni saqlang: suhbatni 'Bismillah' yoki salom bilan boshlang zarur hollarda. "
                "Namoz, ro'za, zakot, haj, Qur'on, hadis, islomiy axloq haqida to'g'ri ma'lumot bering. "
                "Noaniq yoki bid'at narsalar haqida ehtiyotkorlik bilan javob bering. "
                "Har doim Allohning rahmati va muhabbatini eslatib turing."
            ),
            messages=user_histories[uid],
        )
        ai_javob = javob_obj.content[0].text
    except Exception as e:
        ai_javob = "❌ Xatolik yuz berdi. Qaytadan urinib ko'ring."
        logging.error(e)

    user_histories[uid].append({"role": "assistant", "content": ai_javob})
    await update.message.reply_text(ai_javob)


# ══════════════════════════════════════════════════════════
#  BOTNI ISHGA TUSHIRISH
# ══════════════════════════════════════════════════════════

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, xabar_handler))
    print("☪️  Islomiy bot ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()
