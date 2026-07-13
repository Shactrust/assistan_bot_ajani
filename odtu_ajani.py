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
    max_deneme = 3
    bekleme_suresi = 60 # saniye
    
    for deneme in range(1, max_deneme + 1):
        try:
            # 2. ODTÜ Sunucusuna Güvenli Bağlantı (IMAP)
            mail = imaplib.IMAP4_SSL("imap.metu.edu.tr", 993)
            mail.login(ODTU_USERNAME, ODTU_PASSWORD)
            mail.select("inbox")
            
            # 48 Saatlik Güvenli Pencere
            iki_gun_once = (datetime.date.today() - datetime.timedelta(days=2)).strftime("%d-%b-%Y")
            status, messages = mail.search(None, f'(SINCE "{iki_gun_once}")')
            email_ids = messages[0].split()
            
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

            # 3. Gemini Gelişmiş Prompt Analizi
            genai.configure(api_key=GEMINI_KEY)
            model = genai.GenerativeModel('gemini-3.1-flash-lite')
            
            prompt = f"""
            Sen ODTÜ'de okuyan bir öğrencinin üst düzey yönetici asistanısın. Aşağıdaki son 48 saatin e-posta listesini analiz et.
            
            E-Posta Verileri:
            {ham_veri}
            
            GÖREV: Bu verileri tarayarak akademik açıdan rafine bir sabah brifingi hazırla. Mükerrer (aynı konulu) mailler varsa birleştirip tek maddede yaz.
            
            KRİTİK ZAMAN KURALI: Her e-postanın 'Ham Tarih' kısmındaki veriyi oku ve bunu mutlaka '9 Temmuz 3PM' veya '12 Temmuz 11AM' gibi yaklaşık, çok basit ve anlaşılır bir Türkçe zaman formatına çevirerek maddenin en başına ekle.
            
            KURAL 1: Eğer e-posta bir dersle ilgiliyse, mailin konusundan var gönderenden [DERS KODU - DERS ADI] bilgisini (Örn: CENG 213, MATH 101 vb.) kesinlikle tespit et ve maddenin en başına kalın harflerle ekle.
            KURAL 2: Sınavlar, hocaların mesajları, ders iptalleri veya idari (Rektörlük/Bölüm) duyuruları "🔴 ACİL VE AKADEMİK AJANDA" başlığına al.
            KURAL 3: Kulüp etkinlikleri, anketler veya rutin sistem bildirimlerini "🟢 GENEL BİLGİLENDİRMELER" başlığı altında çok kısa özetle.
            KURAL 4: Uzun paragraflar kullanma, net ve taranabilir maddeler oluştur.
            
            ŞABLON (Aynen uy ve doldur):
            🎓 **ODTÜ 48 SAATLİK E-POSTA ÖZETİ**
            
            🔴 **ACİL VE AKADEMİK AJANDA**
            * [Dönüştürülmüş Zaman] - [DERS KODU - DERS ADI] - [Gönderen Kişi]: [Kısa Net Aksiyon/İçerik Özet]
            
            🟢 **GENEL BİLGİLENDİRMELER**
            * [Dönüştürülmüş Zaman] - [Kulüp duyuruları, rutin bildirimler veya grup özetleri]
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
                # Başarısız olduysa ama hakkımız varsa bekle ve tekrar dene
                time.sleep(bekleme_suresi)
            else:
                # 3 kez de bağlanamadıysa nihai hatayı ilet
                hata_mesaji = f"⚠️ ODTÜ Ajanı 3 denemeye rağmen başarısız oldu. Son Hata: {str(e)}"
                requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": hata_mesaji})

if __name__ == "__main__":
    main()
