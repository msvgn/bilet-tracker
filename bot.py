import os
import random
import time
import requests
from bs4 import BeautifulSoup

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

KONTROL_MIN = 45    # En az bekleme süresi (saniye)
KONTROL_MAX = 60    # En fazla bekleme süresi (saniye)
TOPLAM_SURE = 240   # 4 dakika çalışıp kapanır (5 dk'lık cron ile çakışmaz)

HEDEFLER = [
    {
        "ad": "Biletinial - Fosforlu Cevriye",
        "url": "https://biletinial.com/tr-tr/tiyatro/fosforlu-cevriye-ibb",
        "bulunmali": ["bilet al", "seans seç"],     # Bunlardan EN AZ BİRİ geçmeli
        "olmamali": ["tükendi", "satışa kapalı"],   # Bunlardan HİÇBİRİ geçmemeli
    },
    {
        "ad": "İBB Şehir Tiyatroları - Fosforlu Cevriye",
        "url": "https://sehirtiyatrolari.ibb.istanbul/oyun/fosforlu-cevriye",
        "bulunmali": ["bilet al"],
        "olmamali": ["tükendi"],
    },
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}


def tr_kucult(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")


def telegram_gonder(mesaj: str):
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    yanit = requests.post(
        api_url,
        data={"chat_id": CHAT_ID, "text": mesaj},
        timeout=15,
    )
    yanit.raise_for_status()


def site_kontrol_et(hedef: dict) -> bool:
    yanit = requests.get(hedef["url"], headers=HEADERS, timeout=20)
    print(f"--- {hedef['ad']} | HTTP: {yanit.status_code} ---")
    yanit.raise_for_status()

    soup = BeautifulSoup(yanit.text, "html.parser")
    metin = tr_kucult(soup.get_text(" ", strip=True))

    bulunmali = [tr_kucult(k) for k in hedef.get("bulunmali", [])]
    olmamali = [tr_kucult(k) for k in hedef.get("olmamali", [])]

    bulunanlar = [k for k in bulunmali if k in metin]
    yasaklilar = [k for k in olmamali if k in metin]

    print(f"Metin uzunluğu: {len(metin)} | Bulunan: {bulunanlar} | Engelleyen: {yasaklilar}")

    istenen_var = bool(bulunanlar) if bulunmali else True
    if istenen_var and not yasaklilar:
        mesaj = f"🎭 Bilet açıldı: {hedef['ad']}\nHemen kontrol et:\n{hedef['url']}"
        telegram_gonder(mesaj)
        print(f"[BİLET BULUNDU] {hedef['ad']} - Telegram bildirimi gönderildi!")
        return True

    print(f"[YOK] {hedef['ad']}")
    return False


def main():
    baslangic = time.time()
    bildirilenler = set()
    tur = 0

    while time.time() - baslangic < TOPLAM_SURE:
        tur += 1
        print(f"\n=== Tur {tur} ===")

        for idx, hedef in enumerate(HEDEFLER):
            if idx in bildirilenler:
                continue
            try:
                if site_kontrol_et(hedef):
                    bildirilenler.add(idx)
            except Exception as hata:
                print(f"[HATA] {hedef['ad']} kontrol edilemedi: {hata}")
            time.sleep(2)

        if len(bildirilenler) == len(HEDEFLER):
            print("Tüm hedefler için bildirim gönderildi, çalışma sonlandırılıyor.")
            break

        bekleme = random.randint(KONTROL_MIN, KONTROL_MAX)
        kalan = TOPLAM_SURE - (time.time() - baslangic)
        if kalan <= bekleme:
            print("4 dakikalık süre tamamlandı, sıradaki otomatik çalışmaya geçiliyor.")
            break

        print(f"Sonraki kontrol için {bekleme} saniye bekleniyor...")
        time.sleep(bekleme)


if __name__ == "__main__":
    main()
