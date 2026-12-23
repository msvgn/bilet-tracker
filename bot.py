import os
import time
import requests
from bs4 import BeautifulSoup

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

# Takip etmek istediğiniz tüm oyunları/siteleri buraya ekleyin
HEDEFLER = [
    {
        "ad": "Biletinial - Oyun Adı 1",
        "url": "https://biletinial.com/tr-tr/tiyatro/fosforlu-cevriye-ibb",
        "bulunmali": ["bilet al", "seans seç"],     # Bunlardan EN AZ BİRİ geçmeli
        "olmamali": ["tükendi", "satışa kapalı"],    # Bunlardan HİÇBİRİ geçmemeli
    },
    {
        "ad": "İBB Şehir Tiyatroları - Oyun Adı 2",
        "url": "https://sehirtiyatrolari.ibb.istanbul/oyun/fosforlu-cevriye",
        "bulunmali": ["bilet al"],
        "olmamali": ["tükendi"],
    },
    {
        "ad": "Biletix / Passo - Oyun Adı 3",
        "url": "https://ornek-site.com/oyun-3",
        "bulunmali": ["satın al", "bilet seç"],
        "olmamali": ["tüm biletler tükendi"],
    },
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36"
    )
}

def telegram_gonder(mesaj: str):
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    yanit = requests.post(
        api_url,
        data={"chat_id": CHAT_ID, "text": mesaj},
        timeout=15,
    )
    yanit.raise_for_status()

def site_kontrol_et(hedef: dict):
    yanit = requests.get(hedef["url"], headers=HEADERS, timeout=20)
    yanit.raise_for_status()

    soup = BeautifulSoup(yanit.text, "html.parser")
    metin = soup.get_text(" ", strip=True).lower()

    # İstenen kelimelerden en az biri var mı? (Liste boşsa True kabul edilir)
    bulunmali = hedef.get("bulunmali", [])
    istenen_var = any(k.lower() in metin for k in bulunmali) if bulunmali else True

    # İstenmeyen kelimelerden herhangi biri var mı?
    olmamali = hedef.get("olmamali", [])
    yasakli_var = any(k.lower() in metin for k in olmamali)

    if istenen_var and not yasakli_var:
        mesaj = f"🎭 Bilet açıldı: {hedef['ad']}\nHemen kontrol et:\n{hedef['url']}"
        telegram_gonder(mesaj)
        print(f"[BİLET BULUNDU] {hedef['ad']}")
    else:
        print(f"[YOK] {hedef['ad']}")

def main():
    for hedef in HEDEFLER:
        try:
            site_kontrol_et(hedef)
        except Exception as hata:
            # Bir site hata verse bile diğer sitelerin kontrolü kesilmez
            print(f"[HATA] {hedef['ad']} kontrol edilemedi: {hata}")
        time.sleep(2)  # Siteler arası kısa bekleme

if __name__ == "__main__":
    main()
