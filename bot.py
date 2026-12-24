import os
import random
import time
import requests
from bs4 import BeautifulSoup

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

KONTROL_MIN = 45    # En az bekleme süresi (saniye)
KONTROL_MAX = 60    # En fazla bekleme süresi (saniye)
TOPLAM_SURE = 240   # 4 dakika çalışıp kapanır

HEDEFLER = [
    {
        "ad": "Biletinial - Fosforlu Cevriye",
        "url": "https://biletinial.com/tr-tr/tiyatro/fosforlu-cevriye-ibb",
        "buton_kelimeleri": ["biletini al", "bilet al", "bilet seç", "satın al", "koltuk seç", "seans seç"],
        "sabit_buton_sayisi": 2,
    },
    {
        "ad": "İBB Şehir Tiyatroları - Fosforlu Cevriye",
        "url": "https://sehirtiyatrolari.ibb.istanbul/oyun/fosforlu-cevriye",
        "buton_kelimeleri": ["biletini al", "bilet al", "bilet seç", "satın al", "koltuk seç"],
        "sabit_buton_sayisi": 0,
    },
    # --- GEÇİCİ TEST (Test başlayınca bu 2 bloğu silin) ---
    {
        "ad": "TEST - Biletinial",
        "url": "https://biletinial.com/tr-tr/tiyatro/ozgur-turhan-yepyenisi",
        "buton_kelimeleri": ["biletini al", "bilet al", "bilet seç", "satın al", "koltuk seç", "seans seç"],
        "sabit_buton_sayisi": 2,
    },
    {
        "ad": "TEST - İBB",
        "url": "https://sehirtiyatrolari.ibb.istanbul/oyun/bir-ziyaret",
        "buton_kelimeleri": ["biletini al", "bilet al", "bilet seç", "satın al", "koltuk seç"],
        "sabit_buton_sayisi": 0,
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

    # Menü ve alt bilgi alanlarındaki genel linkleri ele
    for bolum in soup(["header", "nav", "footer"]):
        bolum.decompose()

    tum_metin = tr_kucult(soup.get_text(" ", strip=True))
    tukendi_sayisi = tum_metin.count("tükendi")
    aranacaklar = [tr_kucult(k) for k in hedef.get("buton_kelimeleri", [])]
    sabit_esik = hedef.get("sabit_buton_sayisi", 0)

    aktif_butonlar = []
    buton_detaylari = []
    for el in soup.find_all(["a", "button"]):
        yazi = tr_kucult(el.get_text(" ", strip=True))
        if not yazi or len(yazi) > 35:
            continue

        href = (el.get("href") or "").strip().lower()
        if href.startswith("#") and len(href) > 1 and not el.has_attr("onclick"):
            continue

        siniflar = " ".join(el.get("class", [])).lower()
        devre_disi = (
            el.has_attr("disabled")
            or "disabled" in siniflar
            or "pasif" in siniflar
            or "tukendi" in siniflar
            or "sold-out" in siniflar
            or "tükendi" in yazi
            or "kapalı" in yazi
        )
        if devre_disi:
            continue

        if any(k in yazi for k in aranacaklar):
            aktif_butonlar.append(yazi)
            el_id = el.get("id") or "-"
            onclick = (el.get("onclick") or "-")[:40]
            buton_detaylari.append(
                f"tag={el.name} id={el_id} class='{siniflar}' href='{href[:30]}' onclick='{onclick}'"
            )

    print(
        f"Metin uzunluğu: {len(tum_metin)} | "
        f"'tükendi' sayısı: {tukendi_sayisi} | "
        f"Aktif buton: {len(aktif_butonlar)} (sabit eşik: {sabit_esik})"
    )
    if buton_detaylari:
        print(f"Buton detayları: {buton_detaylari}")

    if len(aktif_butonlar) > sabit_esik:
        mesaj = (
            f"🎭 Bilet açıldı: {hedef['ad']}\n"
            f"Bulunan aktif buton sayısı: {len(aktif_butonlar)}\n"
            f"Hemen kontrol et:\n{hedef['url']}"
        )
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
