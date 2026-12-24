import os, io, textwrap, requests, threading
from flask import Flask
from PIL import Image, ImageDraw, ImageFont
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

TOKEN = os.environ["BOT_TOKEN"]
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot animasi ayat hidup"

def cari_ayat(teks):
    # contoh: Al-Fatihah 1  atau  1:1
    teks = teks.strip().lower()
    if ":" in teks:
        s, a = teks.split(":")
        nomor = f"{s.strip()}:{a.strip()}"
    else:
        parts = teks.rsplit(" ", 1)
        if len(parts) == 2 and parts[1].isdigit():
            nama, ayat = parts
        else:
            nama, ayat = teks, "1"
        daftar = requests.get("https://api.alquran.cloud/v1/surah").json()["data"]
        surah = next((x for x in daftar if nama.replace("-", " ") in x["englishName"].lower().replace("-", " ")), daftar[0])
        nomor = f"{surah['number']}:{ayat}"
    ar = requests.get(f"https://api.alquran.cloud/v1/ayah/{nomor}/quran-uthmani").json()["data"]
    idn = requests.get(f"https://api.alquran.cloud/v1/ayah/{nomor}/id.indonesian").json()["data"]
    return ar, idn

def buat_gif(judul, arab, arti, tema):
    W, H = 720, 1280
    warna = {"hujan": (20,40,70), "senja": (90,40,60), "emas": (60,45,10)}.get(tema, (15,50,40))
    try:
        f_judul = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
        f_isi = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 38)
    except:
        f_judul = f_isi = ImageFont.load_default()
    baris = textwrap.wrap(arti, 28)
    frames = []
    for i in range(24):
        img = Image.new("RGB", (W, H), warna)
        d = ImageDraw.Draw(img, "RGBA")
        for x in range(0, W, 60):
            y = (x * 7 + i * 35) % H
            d.line([(x, y), (x-10, y+45)], fill=(180,210,255,140), width=3)
        d.text((W//2, 180), judul, font=f_judul, fill="white", anchor="mm", align="center")
        tampil = baris[: max(1, int(len(baris) * (i+1) / 18))]
        d.multiline_text((W//2, 620), "\n".join(tampil), font=f_isi, fill=(255,240,200), anchor="mm", align="center", spacing=14)
        frames.append(img)
    buf = io.BytesIO()
    frames[0].save(buf, format="GIF", save_all=True, append_images=frames[1:], duration=140, loop=0)
    buf.seek(0)
    return buf

async def balas(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    teks = update.message.text
    tema = "hujan" if "hujan" in teks.lower() else "senja" if "senja" in teks.lower() else "emas" if "emas" in teks.lower() else "hijau"
    bersih = teks
    for k in ["hujan", "senja", "emas"]:
        bersih = bersih.lower().replace(k, "").strip()
    await update.message.reply_text("Sebentar, lagi kubuat animasinya...")
    try:
        ar, idn = cari_ayat(bersih or "Al-Fatihah 1")
        judul = f"{ar['surah']['englishName']} : {ar['numberInSurah']}"
        gif = buat_gif(judul, ar["text"], idn["text"], tema)
        await update.message.reply_animation(gif, caption=f"{ar['text']}\n\n{idn['text']}")
    except Exception as e:
        await update.message.reply_text(f"Gagal, coba format: Al-Fatihah 1 hujan\n({e})")

def jalan_bot():
    bot = Application.builder().token(TOKEN).build()
    bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, balas))
    bot.run_polling()

if __name__ == "__main__":
    threading.Thread(target=jalan_bot, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
