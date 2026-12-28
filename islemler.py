from PyQt5.QtCore import QDate, Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QDialog, QTableWidgetItem

from islem_kaydi import islem_formunu_hazirla, silme_onaylandi_mi


# Tarih, açıklama, kategori, işlem türü, tutar
ORNEK_ISLEMLER = (
    ("16.12.2026", "Otobüs kartı", "Ulaşım", "gider", 80),
    ("16.12.2026", "Kahve", "Yeme İçme", "gider", 40),
    ("15.12.2026", "Burs ödemesi", "Burs", "gelir", 850),
    ("16.12.2026", "Market alışverişi", "Market", "gider", 120),
)


def islem_tarihi(islem):
    return QDate.fromString(islem[0], "dd.MM.yyyy")


def tarih_sirasina_diz(islemler, yeniden_eskiye=True):
    # Ekrandaki sıra değişse de işlemin ortak listedeki indeksini koru.
    return sorted(
        enumerate(islemler),
        key=lambda kayit: islem_tarihi(kayit[1]).toJulianDay(),
        reverse=yeniden_eskiye,
    )


def para_yazisi(tutar):
    return f"{tutar:.2f} TL".replace(".", ",")


def aylik_ozet(islemler, ay):
    gelir = 0
    gider = 0
    kategori_giderleri = {}
    for islem in islemler:
        tarih = islem_tarihi(islem)
        if tarih.year() != ay.year() or tarih.month() != ay.month():
            continue

        kategori, tur, tutar = islem[2:5]
        if tur == "gelir":
            gelir += tutar
        elif tur == "gider":
            gider += tutar
            kategori_giderleri[kategori] = kategori_giderleri.get(kategori, 0) + tutar
    return gelir, gider, kategori_giderleri


def yildizli_mi(islem):
    # Yıldız, işlem bilgilerinden sonra gelen isteğe bağlı altıncı alandır.
    return len(islem) > 5 and islem[5]


def yildiz_durumunu_ayarla(islem, yildizli):
    return (*islem[:5], True) if yildizli else islem[:5]


def tablo_satirlarini_yaz(tablo, kayitlar):
    tablo.setRowCount(len(kayitlar))
    for satir, (kayit_indeksi, islem) in enumerate(kayitlar):
        tarih, aciklama, kategori, tur, tutar = islem[:5]

        tarih_hucresi = QTableWidgetItem(tarih)
        tarih_hucresi.setData(Qt.UserRole, kayit_indeksi)
        tablo.setItem(satir, 0, tarih_hucresi)
        tablo.setItem(satir, 1, QTableWidgetItem(aciklama))
        tablo.setItem(satir, 2, QTableWidgetItem(kategori))

        if tur == "gelir":
            isaret, renk = "+", "#246348"
        else:
            isaret, renk = "-", "#A63248"

        tutar_hucresi = QTableWidgetItem(isaret + para_yazisi(tutar))
        tutar_hucresi.setForeground(QColor(renk))
        tutar_hucresi.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        tablo.setItem(satir, 3, tutar_hucresi)


def kayit_indeksini_al(tablo, satir):
    tarih_hucresi = tablo.item(satir, 0)
    if tarih_hucresi is None:
        return None
    return tarih_hucresi.data(Qt.UserRole)


def islem_dugmelerini_bagla(pencere, gelir_gider, islemler, kategoriler, yenile):
    def kaydi_ekle(islem):
        islemler.insert(0, islem)
        yenile()

    def yeni_islem():
        form = islem_formunu_hazirla(pencere, kategoriler)
        sonuc = form.exec_()
        gelir_gider.kategorileri_guncelle()
        if sonuc == QDialog.Accepted:
            kaydi_ekle(form.yeni_islem)

    def kaydi_sil(kayit_indeksi):
        islemler.pop(kayit_indeksi)
        yenile()

    def islemi_duzenle(tablo, satir):
        kayit_indeksi = kayit_indeksini_al(tablo, satir)
        if kayit_indeksi is None:
            return

        islem = islemler[kayit_indeksi]
        form = islem_formunu_hazirla(pencere, kategoriler)
        form.duzenlemeye_hazirla(islem)
        sonuc = form.exec_()
        gelir_gider.kategorileri_guncelle()

        if sonuc == QDialog.Accepted:
            islemler[kayit_indeksi] = yildiz_durumunu_ayarla(form.yeni_islem, yildizli_mi(islem))
            yenile()
        elif sonuc == form.SILME_ONAYLANDI:
            kaydi_sil(kayit_indeksi)

    def islemi_sil(satir):
        kayit_indeksi = kayit_indeksini_al(gelir_gider.tblGelirGider, satir)
        if kayit_indeksi is not None and silme_onaylandi_mi(pencere):
            kaydi_sil(kayit_indeksi)

    def yildizi_degistir(satir):
        kayit_indeksi = kayit_indeksini_al(gelir_gider.tblGelirGider, satir)
        if kayit_indeksi is None:
            return

        islem = islemler[kayit_indeksi]
        islemler[kayit_indeksi] = yildiz_durumunu_ayarla(islem, not yildizli_mi(islem))
        gelir_gider.tabloyu_doldur()

    pencere.btnYeniIslem.clicked.connect(yeni_islem)
    gelir_gider.yeni_islem_kaydedildi.connect(kaydi_ekle)
    pencere.tblSonIslemler.cellDoubleClicked.connect(
        lambda satir, _sutun: islemi_duzenle(pencere.tblSonIslemler, satir)
    )
    gelir_gider.duzenleme_istendi.connect(
        lambda satir: islemi_duzenle(gelir_gider.tblGelirGider, satir)
    )
    gelir_gider.silme_istendi.connect(islemi_sil)
    gelir_gider.yildiz_degistirme_istendi.connect(yildizi_degistir)
