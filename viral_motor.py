"""
Otonom Viral Trend Ajanı (viral_motor.py)
==========================================
Bağımsız müzik grubu için günlük içerik fikri üretim botu.

Akış:
1) HASHTAG_POOL içinden rastgele 3 hashtag seçilir.
2) RapidAPI üzerinden TikTok'ta bu hashtag'lerle ilgili güncel video
   açıklamaları çekilir.
3) Bu ham trend verisi Google Gemini API'sine (gemini-3.1-flash-lite)
   gönderilir; grubun stüdyo/prova ortamına uygun 3 adet çekime hazır
   video senaryosu üretilir.
4) Üretilen senaryolar Telegram Bot API ile kişisel hesaba, düz metin
   (parse_mode YOK) olarak gönderilir.

Bu betik GitHub Actions üzerinde günlük olarak otomatik çalışacak
şekilde tasarlanmıştır (bkz. .github/workflows/viral_tetikleyici.yml).
"""

import os
import sys
import random

import requests
from google import genai


# ---------------------------------------------------------------------------
# AYARLAR
# ---------------------------------------------------------------------------

# Hashtag havuzu: dilediğin kadar etiket ekleyip çıkarabilirsin.
# Her çalıştırmada bu listeden rastgele 3 tanesi seçilecek.
HASHTAG_POOL = [
    "indieband",
    "livemusic",
    "studiovibes",
    "bandpractice",
    "coverband",
    "musicstudio",
    "originalmusic",
    "newmusicfriday",
]
HASHTAG_SECIM_SAYISI = 3

VIDEO_SAYISI_PER_HASHTAG = 10       # Her hashtag için çekilecek video sayısı
ACIKLAMA_KISALTMA_UZUNLUGU = 150    # Gemini'ye gönderilecek her açıklamanın azami uzunluğu

GEMINI_MODEL = "gemini-3.1-flash-lite"

# --- RapidAPI TikTok arama servisi ------------------------------------------
# ONEMLI: RapidAPI'de TikTok icin birbirinden tamamen farkli endpoint/JSON
# yapisina sahip onlarca servis var. Asagidaki host/URL, yaygin bir
# "TikTok Scraper" tipi servisin ORNEK yapisidir. Kendi abone oldugun API
# farkliysa RAPIDAPI_HOST, RAPIDAPI_URL degerlerini ve
# `_tiktok_yanitini_ayristir` fonksiyonundaki alan adlarini (desc, title vb.)
# o servisin RapidAPI dokumantasyon sayfasindaki "Code Snippets" bolumune
# gore guncellemen gerekir.
RAPIDAPI_HOST = "tiktok-scraper7.p.rapidapi.com"
RAPIDAPI_URL = f"https://{RAPIDAPI_HOST}/feed/search"

TELEGRAM_MESAJ_LIMITI = 3800   # Telegram'ın 4096 karakter sınırına karşı güvenlik payı


# ---------------------------------------------------------------------------
# YARDIMCI FONKSİYONLAR
# ---------------------------------------------------------------------------

def ortam_degiskenlerini_dogrula() -> dict:
    """GitHub Secrets'tan gelmesi gereken ortam değişkenlerini kontrol eder."""
    gerekli = {
        "TELEGRAM_BOT_TOKEN": os.environ.get("TELEGRAM_BOT_TOKEN"),
        "TELEGRAM_CHAT_ID": os.environ.get("TELEGRAM_CHAT_ID"),
        "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY"),
        "RAPIDAPI_KEY": os.environ.get("RAPIDAPI_KEY"),
    }
    eksikler = [isim for isim, deger in gerekli.items() if not deger]

    if eksikler:
        print(f"❌ HATA: Şu GitHub Secret'lar eksik veya boş: {', '.join(eksikler)}")
        print("   Repo > Settings > Secrets and variables > Actions bölümünden ekleyin.")
        sys.exit(1)

    print("✅ Tüm API anahtarları (Secrets) başarıyla okundu.")
    return gerekli


def hashtag_sec() -> list:
    """Havuzdan rastgele HASHTAG_SECIM_SAYISI kadar benzersiz hashtag seçer."""
    if len(HASHTAG_POOL) < HASHTAG_SECIM_SAYISI:
        print(f"❌ HATA: HASHTAG_POOL en az {HASHTAG_SECIM_SAYISI} etiket içermeli.")
        sys.exit(1)

    secilenler = random.sample(HASHTAG_POOL, HASHTAG_SECIM_SAYISI)
    print(f"🎯 Bu turda seçilen hashtag'ler: {', '.join('#' + h for h in secilenler)}")
    return secilenler


def _tiktok_yanitini_ayristir(data: dict) -> list:
    """Farklı RapidAPI TikTok servislerinde sık görülen JSON şekillerini dener."""
    videolar = (
        data.get("data", {}).get("videos")
        or data.get("data", {}).get("aweme_list")
        or data.get("videos")
        or []
    )
    return videolar if isinstance(videolar, list) else []


def tiktok_trendlerini_cek(hashtags: list, rapidapi_key: str) -> list:
    """
    Verilen her hashtag için RapidAPI üzerinden güncel video açıklamalarını çeker.
    Bir hashtag'de hata olsa bile diğerleriyle devam eder (tek nokta arızası olmasın diye).
    """
    tum_aciklamalar = []
    headers = {
        "x-rapidapi-key": rapidapi_key,
        "x-rapidapi-host": RAPIDAPI_HOST,
    }

    for tag in hashtags:
        try:
            params = {
                "keywords": tag,
                "count": str(VIDEO_SAYISI_PER_HASHTAG),
                "cursor": "0",
                "region": "US",
            }
            yanit = requests.get(RAPIDAPI_URL, headers=headers, params=params, timeout=20)
            yanit.raise_for_status()
            data = yanit.json()

            videolar = _tiktok_yanitini_ayristir(data)

            for v in videolar:
                aciklama = (
                    v.get("desc")
                    or v.get("description")
                    or v.get("video_description")
                    or v.get("title")
                )
                if aciklama:
                    aciklama = aciklama.strip()[:ACIKLAMA_KISALTMA_UZUNLUGU]
                    tum_aciklamalar.append(f"#{tag}: {aciklama}")

            print(f"✅ '#{tag}' için {len(videolar)} video verisi çekildi.")

        except requests.exceptions.RequestException as e:
            print(f"⚠️ UYARI: '#{tag}' için TikTok verisi çekilemedi (bağlantı hatası): {e}")
            continue
        except (KeyError, ValueError, AttributeError) as e:
            print(f"⚠️ UYARI: '#{tag}' için gelen veri beklenmeyen formatta: {e}")
            continue

    if not tum_aciklamalar:
        print("⚠️ UYARI: Hiçbir hashtag için trend verisi çekilemedi. "
              "Gemini genel müzik trendlerine göre üretim yapacak.")

    return tum_aciklamalar


def gemini_senaryo_uret(trend_verileri: list, gemini_api_key: str):
    """Toplanan trend verilerini Gemini'ye göndererek 3 çekime hazır video senaryosu üretir."""

    trend_metni = "\n".join(trend_verileri) if trend_verileri else (
        "Güncel trend verisi çekilemedi; genel olarak güncel müzik/prova/stüdyo "
        "içerik trendlerine göre üret."
    )

    sistem_talimati = (
        "Sen bağımsız bir müzik grubu için çalışan, kısa video (TikTok/Reels) "
        "içeriklerinde uzmanlaşmış bir sosyal medya prodüktörüsün. "
        "Yanıtların HER ZAMAN düz metin (plain text) olmalı; markdown, yıldız (*), "
        "alt çizgi (_), diyez (#) başlık işareti KULLANMA. Yanıtın olduğu gibi "
        "Telegram'a gönderilecek."
    )

    kullanici_promptu = f"""Aşağıda TikTok'ta şu an ilgili hashtag'lerde öne çıkan
güncel video açıklamaları listelenmiştir:
---
{trend_metni}
---

Bu trendlerden ilham alarak, bağımsız bir müzik grubunun STÜDYO ve PROVA
ortamında çekebileceği 3 adet KISA VİDEO (15-30 saniye, TikTok/Reels) senaryosu üret.

Senaryolar KESİNLİKLE jenerik olmasın. Her senaryoda şu 5 başlığı NOKTASI NOKTASINA doldur:

1. BAŞLIK: Senaryonun kısa adı
2. KAMERA AÇISI: Kamera tam olarak nereden, nasıl çekim yapacak (ör: "Baterinin arkasından, geniş açı, yavaş zoom-in")
3. KİM GÖRÜNECEK: Hangi grup üyesi/üyeleri, ekranda tam olarak ne yaparken görünecek
4. EKRAN KANCASI (HOOK): Videonun ilk 2 saniyesinde ekrana yazılacak birebir metin
5. AKIŞ: 15-30 saniyelik video için saniye saniye kısa çekim akışı

3 senaryoyu numaralandır, aralarına birer boş satır koy."""

    try:
        client = genai.Client(api_key=gemini_api_key)
        yanit = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=kullanici_promptu,
            config={
                "system_instruction": sistem_talimati,
                "temperature": 1.0,
                "max_output_tokens": 2048,
            },
        )

        if not yanit.text:
            print("❌ HATA: Gemini boş yanıt döndürdü (içerik güvenlik filtresine takılmış olabilir).")
            return None

        print("✅ Gemini'dan 3 video senaryosu başarıyla üretildi.")
        return yanit.text.strip()

    except Exception as e:
        print(f"❌ HATA: Gemini API isteği başarısız oldu: {e}")
        return None


def telegrama_gonder(mesaj: str, token: str, chat_id: str) -> bool:
    """
    Mesajı Telegram'a DÜZ METİN olarak gönderir.
    parse_mode KASITLI OLARAK kullanılmıyor: Gemini çıktısındaki olası
    '*', '_' gibi karakterlerin Telegram'ın Markdown ayrıştırıcısını
    kırıp '400 Bad Request' hatası vermesini önlemek için.
    4096 karakter sınırını aşan mesajlar otomatik olarak parçalara bölünür.
    """
    url = f"https://api.telegram.org/bot{token}/sendMessage"

    parcalar = [
        mesaj[i:i + TELEGRAM_MESAJ_LIMITI]
        for i in range(0, len(mesaj), TELEGRAM_MESAJ_LIMITI)
    ] or [mesaj]

    tamamen_basarili = True
    for i, parca in enumerate(parcalar, start=1):
        payload = {
            "chat_id": chat_id,
            "text": parca,
            # NOT: "parse_mode" KASITLI OLARAK burada yok.
        }
        try:
            yanit = requests.post(url, json=payload, timeout=20)
            yanit.raise_for_status()
            print(f"✅ Telegram mesajı gönderildi ({i}/{len(parcalar)}).")
        except requests.exceptions.RequestException as e:
            tamamen_basarili = False
            print(f"❌ HATA: Telegram mesajı gönderilemedi ({i}/{len(parcalar)}): {e}")
            if getattr(e, "response", None) is not None:
                print(f"   Telegram yanıtı: {e.response.text}")

    return tamamen_basarili


# ---------------------------------------------------------------------------
# ANA AKIŞ
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print("🎸 Otonom Viral Trend Ajanı başlatıldı.")
    print("=" * 60)

    secrets = ortam_degiskenlerini_dogrula()
    hashtags = hashtag_sec()
    trend_verileri = tiktok_trendlerini_cek(hashtags, secrets["RAPIDAPI_KEY"])
    senaryolar = gemini_senaryo_uret(trend_verileri, secrets["GEMINI_API_KEY"])

    if not senaryolar:
        hata_mesaji = (
            "⚠️ Otonom Viral Trend Ajanı: Bugün senaryo üretilemedi "
            "(Gemini API hatası). Lütfen GitHub Actions loglarını kontrol et."
        )
        telegrama_gonder(hata_mesaji, secrets["TELEGRAM_BOT_TOKEN"], secrets["TELEGRAM_CHAT_ID"])
        print("❌ İşlem hata ile sonuçlandı (Gemini).")
        sys.exit(1)

    baslik = (
        "🎬 Günün Viral Video Senaryoları\n"
        f"Seçilen etiketler: {', '.join('#' + h for h in hashtags)}\n\n"
    )
    tam_mesaj = baslik + senaryolar

    gonderim_basarili = telegrama_gonder(
        tam_mesaj, secrets["TELEGRAM_BOT_TOKEN"], secrets["TELEGRAM_CHAT_ID"]
    )

    if gonderim_basarili:
        print("🎉 İşlem başarıyla tamamlandı.")
    else:
        print("❌ İşlem Telegram gönderiminde hata ile sonuçlandı.")
        sys.exit(1)


if __name__ == "__main__":
    main()
