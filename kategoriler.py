from PyQt5.QtWidgets import QInputDialog


VARSAYILAN_KATEGORILER = {
    "Maaş": "gelir",
    "Burs": "gelir",
    "Market": "gider",
    "Ulaşım": "gider",
    "Yurt": "gider",
    "Kira": "gider",
    "Yemek": "gider",
}


def kategorileri_hazirla(islemler=()):
    kategoriler = {ad: {tur} for ad, tur in VARSAYILAN_KATEGORILER.items()}
    for islem in islemler:
        kategori, tur = islem[2:4]
        kategoriler.setdefault(kategori, set()).add(tur)
    return kategoriler


def kategori_adlari(kategoriler, tur=None):
    return [ad for ad, turler in kategoriler.items() if tur is None or tur in turler]


def kategori_ekle(ebeveyn, kategoriler, tur=None, ad=None):
    if tur is None:
        secilen, onaylandi = QInputDialog.getItem(
            ebeveyn, "Kategori Ekle", "Kategori türü", ("Gider", "Gelir"), 0, False
        )
        if not onaylandi:
            return None
        tur = secilen.lower()

    if ad is None:
        ad, onaylandi = QInputDialog.getText(ebeveyn, "Kategori Ekle", "Kategori adı")
        if not onaylandi:
            return None

    ad = ad.strip()
    if not ad:
        return None

    kategoriler.setdefault(ad, set()).add(tur)
    return ad
