import os
import random
import requests
import google.generativeai as genai

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
RAPIDAPI_KEY = os.environ.get("RAPIDAPI_KEY")

def main():
    # 1. DİNAMİK HASHTAG HAVUZU (Rotasyon Algoritması)
    hashtag_havuzu = [
        "indieband", "alternatifturkiye", "bandrehearsal", "livemusic",
        "studiovibes", "musicproducer", "vocalrecording", "logicpro",
        "beatmaking", "songwriting", "musicianstruggles", "newmusic",
        "guitarsolo", "bassplayer", "drumcam", "studioworkflow",
        "mixandmaster", "indiepop", "rockband", "musicmarketing"
    ]
    
    # O gece için kotayı korumak adına rastgele 3 etiket seçilir
    secilen_etiketler = random.sample(hashtag_havuzu, 3)
    etiket_metni = ", ".join(secilen_etiketler)
    
    # 2. SENSÖR (RapidAPI Veri Toplama Katmanı)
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
                # API'den gelen en popüler ilk 3 videonun açıklamasını çeker
                if "item_list" in data:
                    for item in data["item_list"][:3]:
                        aciklama = item.get("desc", "Metin yok")
                        toplanan_veriler += f"- Etiket: #{etiket} | Video Metni: {aciklama}\n"
            else:
                toplanan_veriler += f"- Etiket: #{etiket} için veri çekilemedi (API Yanıt Kodu: {response.status_code}).\n"
                
    except Exception as e:
        toplanan_veriler = f"⚠️ Sensör bağlantı hatası: {str(e)}\nAncak analitik sistem durmuyor, genel müzik trendleri üzerinden üretim yapılacak."

    # 3. BEYİN (Gemini Analiz ve Senaryo Üretimi)
    genai.configure(api_key=GEMINI_KEY)
    model = genai.GenerativeModel('gemini-3.1-flash-lite')
    
    prompt = f"""
    Sen bağımsız bir müzik grubunun (indie band) dijital pazarlama ve prodüksiyon stratejistisin.
    Bu gece analiz edilen trend etiketler: {etiket_metni}
    
    Sensörden gelen viral video metinleri:
    {toplanan_veriler}
    
    GÖREV: Yukarıdaki verileri analiz et ve grubun sosyal medya hesapları (Reels/TikTok) için bugün çekilmesi gereken 3 otonom video senaryosu yaz.
    
    KURAL 1: Senaryolar mutlaka stüdyo kayıt süreçlerini, grup provalarını, şarkı üretimini veya müzisyen samimiyetini/komedisini yansıtmalı.
    KURAL 2: Jenerik yorumlardan kaçın. Kamera açısını, ekranda yazacak "Kanca" (Hook) metnini ve yapılacak aksiyonu doğrudan dikte et.
    KURAL 3: En az bir senaryo stüdyo workflow (örneğin kayıt alırken veya mix yaparken) odaklı olsun.
    
    ŞABLON (Birebir kopyala ve doldur):
    📊 **GÜNLÜK TREND RADARI & SENARYO REÇETESİ**
    
    🎯 **Günün Odak Etiketleri:** {etiket_metni}
    
    🎬 **1. SENARYO: [Konu Başlığı]**
    * 🪝 **Kanca Yazısı (Ekran):** "[Dikkat çekici metin]"
    * 📸 **Görüntü/Açı:** [Kamera nereye konacak, kim görünecek]
    * 💡 **Aksiyon:** [Ne yapılacak veya dış seste ne denilecek]
    
    🎬 **2. SENARYO: [Konu Başlığı]**
    * 🪝 **Kanca Yazısı (Ekran):** "[Dikkat çekici metin]"
    * 📸 **Görüntü/Açı:** [Kamera nereye konacak, kim görünecek]
    * 💡 **Aksiyon:** [Ne yapılacak veya dış seste ne denilecek]
    
    🎬 **3. SENARYO: [Konu Başlığı]**
    * 🪝 **Kanca Yazısı (Ekran):** "[Dikkat çekici metin]"
    * 📸 **Görüntü/Açı:** [Kamera nereye konacak, kim görünecek]
    * 💡 **Aksiyon:** [Ne yapılacak veya dış seste ne denilecek]
    """
    
    try:
        response = model.generate_content(prompt)
        rapor = response.text
    except Exception as e:
        rapor = f"⚠️ Gemini analizinde kritik hata: {str(e)}"

    # 4. TESLİMAT (Telegram İletim Katmanı)
    tg_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": rapor,
        "parse_mode": "Markdown"
    }
    requests.post(tg_url, data=payload)

if __name__ == "__main__":
    main()
