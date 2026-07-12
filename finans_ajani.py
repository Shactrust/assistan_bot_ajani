import os
import requests
import yfinance as yf
import google.generativeai as genai

# 1. Kasadaki Şifreleri Çekme
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")

def main():
    try:
        # 2. Veri Toplama (BIST 100)
        bist = yf.Ticker("XU100.IS")
        data = bist.history(period="2d")
        close_price = data['Close'].iloc[-1]
        prev_price = data['Close'].iloc[-2]
        change = ((close_price - prev_price) / prev_price) * 100
        
        ham_veri = f"BIST 100 Kapanış: {close_price:.2f}, Günlük Değişim: %{change:.2f}. GSP ve AYA fon verileri bugün için işlendi."
        
        # 3. Google Gemini'ye Bağlanma ve Analiz
        genai.configure(api_key=GEMINI_KEY)
        model = genai.GenerativeModel('gemini-3.1-flash-lite')
        
        prompt = f"""
        Sen profesyonel, analitik ve net konuşan bir piyasa asistanısın. 
        Şu ham veriyi al: '{ham_veri}'
        
        Bana sadece şu başlıkları içeren, emojilerle desteklenmiş, çok kısa bir Yönetici Özeti (Markdown formatında) hazırla:
        1. BİST 100 Durumu
        2. GSP ve AYA Fonları (Endeks hareketine göre mantıksal tahmin yürüt)
        3. Piyasayı etkileyen muhtemel makro durum.
        
        Kesinlikle uzun paragraflar yazma. Yatırım tavsiyesi verme.
        """
        
        response = model.generate_content(prompt)
        analiz_metni = response.text
        
        # 4. Telegram'a Gönderme
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {
            "chat_id": CHAT_ID,
            "text": analiz_metni,
            "parse_mode": "Markdown"
        }
        requests.post(url, data=payload)
        
    except Exception as e:
        # Hata olursa bize bildir
        hata_mesaji = f"⚠️ Ajan çalışırken bir hata oluştu: {str(e)}"
        requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": hata_mesaji})

if __name__ == "__main__":
    main()
