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
    hashtag_havuzu = [
        "indieband", "alternatifturkiye", "bandrehearsal", "livemusic",
        "studiovibes", "musicproducer", "vocalrecording", "logicpro",
        "beatmaking", "songwriting", "musicianstruggles", "newmusic",
        "guitarsolo", "bassplayer", "drumcam", "studioworkflow",
        "mixandmaster", "indiepop", "rockband", "musicmarketing"
    ]
    
    secilen_etiketler = random.sample(hashtag_havuzu, 3)
    etiket_metni = ", ".join(secilen_etiketler)
    
    url = "https://tiktok-api23.p.rapidapi.com/api/search/video"
    headers = {
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host": "tiktok-api23.p.rapidapi.com"
    }
    
    toplanan_veriler = ""
    
    try:
        for etiket in secilen_etiketler:
            querystring = {"keyword": etiket, "cursor": "0"}
            response = requests.get(url, headers=headers, params=querystring, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if "item_list" in data:
                    for item in data["item_list"][:3]:
                        aciklama = item.get("desc", "Metin yok")
                        toplanan_veriler += f"- Etiket: #{etiket} | Video Metni: {aciklama}\n"
            else:
                toplanan_veriler += f"- Etiket: #{etiket} için veri çekilemedi (Hata: {response.status_code}).\n"
                
    except Exception as e:
        toplanan_veriler = f"⚠️ Sensör bağlantı hatası: {str(e)}\nGenel trendler üzerinden üretim yapılacak."

    genai.configure(api_key=GEMINI_KEY)
    model = genai.GenerativeModel('gemini-3.1-flash-lite')
    
    prompt = f"""
    Sen bağımsız bir müzik grubunun dijital pazarlama ve prodüksiyon stratejistisin.
    Analiz edilen etiketler: {etiket_metni}
    
    Viral video metinleri:
    {toplanan_veriler}
    
    GÖREV: Yukarıdaki verileri analiz et ve grubun sosyal medya hesapları için 3 video senaryosu yaz. Stüdyo kayıt süreçlerini ve grup provalarını yansıt. Jenerik olma, kamera açısını ve kanca metnini dikte et.
    
    ŞABLON:
    📊 **GÜNLÜK TREND RADARI & SENARYO REÇETESİ**
    🎯 **Günün Odak Etiketleri:** {etiket_metni}
    
    🎬 **1. SENARYO: [Konu Başlığı]**
    * 🪝 **Kanca Yazısı (Ekran):** "[Dikkat çekici metin]"
    * 📸 **Görüntü/Açı:** [Kamera nereye konacak, kim görünecek]
    * 💡 **Aksiyon:** [Ne yapılacak veya dış seste ne denilecek]
    
    (Aynı formatı 2. ve 3. senaryo için tekrarla)
    """
    
    try:
        response = model.generate_content(prompt)
        rapor = response.text
    except Exception as e:
        rapor = f"⚠️ Gemini analizinde hata: {str(e)}"

    tg_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": rapor,
        "parse_mode": "Markdown"
    }
    requests.post(tg_url, data=payload)

if __name__ == "__main__":
    main()
