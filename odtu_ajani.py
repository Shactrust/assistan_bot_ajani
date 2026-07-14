import imaplib
import email
from email.header import decode_header
import datetime
import time
import os
import requests
import google.generativeai as genai

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
ODTU_USERNAME = os.environ.get("ODTU_USERNAME") 
ODTU_PASSWORD = os.environ.get("ODTU_PASSWORD")

def metni_coz(s):
    if not s: return ""
    decoded_words = decode_header(s)
    result = ""
    for word, encoding in decoded_words:
        if isinstance(word, bytes):
            result += word.decode(encoding or "utf-8", errors="ignore")
        else:
            if isinstance(word, str):
                result += word
    return result

def main():
    print("Ajan başlatıldı...")
    max_deneme = 3
    bekleme_suresi = 60
    
    for deneme in range(1, max_deneme + 1):
        try:
            print(f"Bağlantı denemesi: {deneme}")
            mail = imaplib.IMAP4_SSL("imap.metu.edu.tr", 993)
            mail.login(ODTU_USERNAME, ODTU_PASSWORD)
            mail.select("inbox")
            
            # Zaman aralığını standart (son 48 saat) olarak bırakıyoruz
            iki_gun_once = (datetime.date.today() - datetime.timedelta(days=2)).strftime("%d-%b-%Y")
            status, messages = mail.search(None, f'(SINCE "{iki_gun_once}")')
            
            if status != "OK":
                print("Mail arama başarısız.")
                continue

            email_ids = messages[0].split()
            print(f"Bulunan mail sayısı: {len(email_ids)}")
            
            mail_listesi = []
            for e_id in email_ids[-30:]: 
                res, msg = mail.fetch(e_id, "(RFC822)")
                for response in msg:
                    if isinstance(response, tuple):
                        msg_obj = email.message_from_bytes(response[1])
                        konu = metni_coz(msg_obj["Subject"])
                        kimden = metni_coz(msg_obj["From"])
                        kimden_kisa = kimden.split('<')[0].strip()
                        tarih_ham = msg_obj.get("Date")
                        mail_listesi.append(f"- Ham Tarih: {tarih_ham} | Kimden: {kimden_kisa} | Konu: {konu}")
                        
            mail.logout()
            
            ham_veri = "\n".join(mail_listesi) if mail_listesi else "Son 48 saatte yeni e-posta kaydı bulunmamaktadır."
            print(f"Gemini'a gönderilecek veri uzunluğu: {len(ham_veri)}")

            genai.configure(api_key=GEMINI_KEY)
            model = genai.GenerativeModel('gemini-3.1-flash-lite')
            
            prompt = f"""
            Sen ODTÜ'de okuyan bir öğrencinin asistanısın. Aşağıdaki son 48 saatin e-posta listesini analiz et.
            Veriler: {ham_veri}
            GÖREV: Akademik bir sabah brifingi hazırla.
            KRİTİK: Eğer 'Son 48 saatte yeni e-posta kaydı bulunmamaktadır' verisi gelirse, "Yeni bir akademik bildirim bulunmuyor." şeklinde kısa bir cevap ver.
            
            ŞABLON:
            🎓 ODTÜ 48 SAATLİK E-POSTA ÖZETİ
            
            🔴 ACİL VE AKADEMİK AJANDA
            * [Zaman] - [DERS KODU] - [Gönderen]: [Özet]
            
            🟢 GENEL BİLGİLENDİRMELER
            * [Zaman] - [İçerik]
            """
            
            response = model.generate_content(prompt)
            print("Gemini analizi tamamlandı.")
            
            # KRİTİK DEĞİŞİKLİK: parse_mode tamamen kaldırıldı.
            payload = {"chat_id": CHAT_ID, "text": response.text}
            res = requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", data=payload)
            
            print(f"Telegram Yanıt Kodu: {res.status_code}")
            if res.status_code != 200:
                print(f"Telegram Hata Metni: {res.text}")
            
            return 
            
        except Exception as e:
            print(f"Hata oluştu: {str(e)}")
            if deneme < max_deneme:
                time.sleep(bekleme_suresi)
            else:
                # Fallback (hata bildirim) mesajından da Markdown kurallarını çıkardık
                requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": f"⚠️ ODTÜ Ajanı hata: {str(e)}"})

if __name__ == "__main__":
    main()
