import os
import time
import requests
import yfinance as yf
import google.generativeai as genai

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")

def main():
    max_deneme = 3
    bekleme_suresi = 60 # saniye
    
    for deneme in range(1, max_deneme + 1):
        try:
            # 2. Veri Toplama (BIST 100)
            bist = yf.Ticker("XU100.IS")
            data = bist.history(period="2d")
            close_price = data['Close'].iloc[-1]
            prev_price = data['Close'].iloc[-2]
            change = ((close_price - prev_price) / prev_price) * 100
            
            ham_veri = f"BIST 100 Kapanış: {close_price:.2f}, Günlük Değişim: %{change:.2f}. GSP ve AYA fon verileri bugün için işlendi."
            
            # 3. Google Gemini Analiz Katmanı
            genai.configure(api_key=GEMINI_KEY)
            model = genai.GenerativeModel('gemini-3.1-flash-lite')
            
            prompt = f"""
            Sen üst düzey bir finans analistisin. Verileri ezber kalıplarla değil, soğukkanlı ve analitik bir dille yorumlarsın.
            Bugünün ham verisi: '{ham_veri}'
            
            GÖREV: Aşağıdaki Markdown şablonunu BİREBİR kullanarak, sadece sana verilen matematiksel verilere sadık bir özet oluştur.
            KURAL 1: Genel geçer "enflasyon, risk iştahı" gibi uydurma veya jenerik makro yorumlar YAPMA. Eğer elimizde makro veri yoksa, "Özel bir haber akışı yok" de.
            KURAL 2: GSP ve AYA hisse yoğun fonlardır. BIST 100 artmışsa bu fonlar artar, düştüyse düşer. This matematiği kısaca yorumla.
            KURAL 3: Sadece net rakamları konuş.
            
            ŞABLON (Aynen kopyala ve doldur):
            📅 **GÜNLÜK PİYASA RAPORU**
            
            📊 **BİST 100 ENDEKSİ**
            * Kapanış: [Rakam]
            * Değişim: [Yüzde] [🟢 veya 🔴]
            * Piyasaya Bakış: [Sadece veriye dayalı 1 cümlelik çok kısa teknik analiz. Jenerik yorum yok.]
            
            💼 **PORTFÖY DURUMU**
            * **GSP & AYA Etkisi:** [Endekse göre bu iki hisse fonunun olası yönünü yaz]
            """
            
            response = model.generate_content(prompt)
            analiz_metni = response.text
            
            # 4. Telegram İletim Katmanı
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
            payload = {
                "chat_id": CHAT_ID,
                "text": analiz_metni,
                "parse_mode": "Markdown"
            }
            requests.post(url, data=payload)
            return # Başarılı olduysa fonksiyondan çık, döngüyü bitir.
            
        except Exception as e:
            if deneme < max_deneme:
                # Başarısız olduysa ama deneme hakkımız varsa bekle ve tekrar dene
                time.sleep(bekleme_suresi)
            else:
                # 3 deneme de başarısız olduysa Telegram'a nihai hatayı bildir
                hata_mesaji = f"⚠️ BIST Ajanı 3 denemeye rağmen başarısız oldu. Son Hata: {str(e)}"
                requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": hata_mesaji})

if __name__ == "__main__":
    main()
