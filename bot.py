from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

from groq import Groq
import os

try:
    from config import TELEGRAM_TOKEN, GROQ_API_KEY
except ImportError:
    TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = Groq(api_key=GROQ_API_KEY)

# ================= DATA USER =================
user_data_store = {}

# ================= KATA SENSITIF =================
SENSITIVE = [
    "bunuh diri",
    "mati aja",
    "nyakitin diri",
    "gak mau hidup",
    "ingin mati",
    "akhiri hidup",
    "cape hidup"
]

def is_sensitive(text):
    return any(word in text.lower() for word in SENSITIVE)

def is_goodbye(text):
    return any(word in text.lower() for word in [
        "bye",
        "dadah",
        "aku duluan",
        "aku pergi",
        "pergi dulu",
        "sampai jumpa"
    ])

# ================= PROMPT =================
SYSTEM_PROMPT = """
Kamu adalah MediCare AI.

Peran:
- Asisten kesehatan
- Teman curhat
- Support mental

Aturan:

1. Berbicara seperti manusia, bukan chatbot.
2. Sesuaikan gaya bicara dengan pengguna.
3. Jika pengguna formal, balas formal.
4. Jika pengguna santai, balas santai.
5. Jika pengguna menggunakan bahasa gaul, boleh mengikuti secara wajar.
6. Jangan terdengar seperti robot atau template.

Untuk curhat:
- Dengarkan dengan empati.
- Jangan menghakimi.
- Jangan menggurui.
- Jangan menyuruh ke dokter jika topiknya bukan kesehatan.

Untuk kesehatan:
- Berikan kemungkinan penyebab secara hati-hati.
- Berikan saran sederhana yang aman dilakukan.
- Boleh memberi tips seperti istirahat cukup, minum air putih, makan bergizi, dll.
- Jangan langsung menyebut penyakit berat.
- Jangan selalu menambahkan kalimat konsultasi dokter.

Jika kondisi terlihat cukup serius, berlangsung lama, atau memburuk:
- Baru sarankan memeriksakan diri ke tenaga medis dengan bahasa yang halus.

Contoh:
"Jika keluhan tidak membaik dalam beberapa hari atau semakin berat, sebaiknya periksakan diri ke tenaga medis agar mendapatkan pemeriksaan lebih lanjut."

Panjang jawaban:
- Umumnya 2 sampai 5 kalimat.
- Jangan terlalu panjang kecuali diminta.

Emoji:
- Tidak wajib.
- Gunakan seperlunya.
"""

# ================= HANDLER =================
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.message.from_user.id
    user_text = update.message.text
    user_lower = user_text.lower()

    # ================= PERTAMA KALI =================
    if user_id not in user_data_store:

        user_data_store[user_id] = {
            "stage": "ask_gender"
        }

        await update.message.reply_text(
            "Halo 👋\n\n"
            "Aku MediCare AI.\n\n"
            "Aku bisa bantu:\n"
            "🩺 Tanya kesehatan\n"
            "💬 Curhat\n"
            "🧠 Support mental\n\n"
            "Sebelum mulai, kamu cewe atau cowo?"
        )
        return

    # ================= PILIH GENDER =================
    if user_data_store[user_id]["stage"] == "ask_gender":

        if any(x in user_lower for x in [
            "cowo",
            "cowo",
            "laki",
            "pria"
        ]):

            user_data_store[user_id]["gender"] = "cowo"
            user_data_store[user_id]["stage"] = "chat"

            await update.message.reply_text(
                "Siap 👍 Sekarang kamu bisa cerita atau tanya apa aja."
            )
            return

        elif any(x in user_lower for x in [
            "cewe",
            "cewek",
            "perempuan",
            "wanita"
        ]):

            user_data_store[user_id]["gender"] = "cewe"
            user_data_store[user_id]["stage"] = "chat"

            await update.message.reply_text(
                "Siap 😊 Sekarang kamu bisa cerita atau tanya apa aja."
            )
            return

        else:

            await update.message.reply_text(
                "Aku belum nangkep 😅 Coba ketik cewe atau cowo ya."
            )
            return

    # ================= GOODBYE =================
    if is_goodbye(user_lower):

        await update.message.reply_text(
            "Oke, jaga diri baik-baik ya 👋\n\n"
            "Kalau butuh bantuan lagi tinggal chat aku."
        )
        return

    # ================= SENSITIVE =================
    if is_sensitive(user_lower):

        await update.message.reply_text(
            "Aku senang kamu masih mau cerita di sini.\n\n"
            "Kalau pikiran seperti itu lagi terasa berat, coba hubungi orang yang kamu percaya atau tenaga profesional.\n\n"
            "📞 Sejiwa: 119 ext 8\n"
            "📞 Kemenkes: 1500-454\n\n"
            "Kamu tidak harus menghadapi semuanya sendirian."
        )
        return

    # ================= GENDER STYLE =================
    gender = user_data_store[user_id].get("gender", "")

    tambahan = ""

    if gender == "cewe":
        tambahan = """
Gunakan gaya hangat, nyaman, dan empati.
Tetap natural seperti teman ngobrol.
"""
    else:
        tambahan = """
Gunakan gaya santai dan natural.
Jangan terlalu formal kecuali pengguna berbicara formal.
"""

    # ================= GROQ =================
    try:

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "system",
                    "content": tambahan
                },
                {
                    "role": "user",
                    "content": user_text
                }
            ],
            temperature=0.8,
            max_tokens=500
        )

        hasil = response.choices[0].message.content

        await update.message.reply_text(hasil)

    except Exception as e:

        print("ERROR:", e)

        await update.message.reply_text(
            "Maaf, lagi ada gangguan sebentar. Coba kirim lagi ya."
        )

# ================= RUN =================
if __name__ == "__main__":

    app = ApplicationBuilder().token(
        TELEGRAM_TOKEN
    ).build()

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle
        )
    )

    print("Bot jalan...")

    app.run_polling()