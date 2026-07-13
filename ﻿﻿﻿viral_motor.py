import os
import random
import requests
import google.generativeai as genai

# Güvenli Ortam Değişkenleri
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
RAPIDAPI_KEY = os.environ.get("RAPIDAPI_KEY")

def main():
    print(f"Çalışma dizini: {os.getcwd()}")
    
    hashtag_havuzu = [
        "indieband", "alternatifturkiye", "bandrehearsal", "livemusic",
        "studiovibes", "musicproducer", "vocalrecording", "logicpro",
        "beatmaking", "songwriting", "musicianstruggles", "newmusic"
    ]
    
    secilen_etiketler = random.sample(hashtag_havuzu, 3)
    etiket_metni = ", ".join(secilen_etiketler)
    
    url = "https://tiktok-api23.p.rapidapi.com/api/search/video"
    headers = {
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host": "tiktok-api23.p.rapidapi.com"
    }
    
    toplanan_veriler = ""
    for etiket in secilen_etiketler:
        try:
            response = requests.get(url, headers=headers, params={"keyword": etiket, "cursor": "0"}, timeout=15)
            if response.status_code == 200:
                data = response.json()
                for item in data.get("item_list", [])[:3]:
                    toplanan_veriler += f"- Etiket: #{etiket} | Metin: {item.get('desc', 'Yok')}\n"
        except Exception as e:
            print(f"Hata: {e}")

    genai.configure(api_key=GEMINI_KEY)
    model = genai.GenerativeModel('gemini-3.1-flash-lite')
    
    prompt = f"Sen bir müzik grubu stratejistisin. Şu trend verilerini analiz et: {toplanan_veriler}. Grubun stüdyo ve prova süreçlerine uygun, kamera açıları ve kanca metinleri içeren 3 Reels senaryosu yaz."
    
    try:
        response = model.generate_content(prompt)
        payload = {"chat_id": CHAT_ID, "text": response.text, "parse_mode": "Markdown"}
        requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", data=payload)
        print("Rapor başarıyla iletildi.")
    except Exception as e:
        print(f"İletim hatası: {e}")

if __name__ == "__main__":
    main()
