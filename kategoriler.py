from PyQt5.QtWidgets import QInputDialog


VARSAYILAN_KATEGORILER = ("Maaş", "Burs", "Market", "Ulaşım", "Yurt", "Kira", "Yemek")


def kategorileri_hazirla(islemler=()):
    kategoriler = list(VARSAYILAN_KATEGORILER)
    for islem in islemler:
        kategori = islem[2]
        if kategori not in kategoriler:
            kategoriler.append(kategori)
    return kategoriler


def kategori_ekle(ebeveyn, kategoriler):
    ad, onaylandi = QInputDialog.getText(ebeveyn, "Kategori Ekle", "Kategori adı")
    ad = ad.strip()
    if not onaylandi or not ad:
        return None

    if ad not in kategoriler:
        kategoriler.append(ad)
    return ad
