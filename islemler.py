from decimal import Decimal

from PyQt5.QtCore import QDate, Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QDialog, QTableWidgetItem

from arayuz_stili import mesaj_goster, tema_rengi
from hatirlaticilar import odeme_kategorisi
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
    return islem_ozeti(
        islem for islem in islemler if islem_ayi_uyuyor(islem_tarihi(islem), ay)
    )


def islem_ayi_uyuyor(tarih, ay):
    return (tarih.year(), tarih.month()) == (ay.year(), ay.month())


def islem_ozeti(islemler):
    gelir = 0
    gider = 0
    kategori_giderleri = {}
    for islem in islemler:
        kategori, tur, tutar = islem[2:5]
        if tur == "gelir":
            gelir += tutar
        elif tur == "gider":
            gider += tutar
            kategori_giderleri[kategori] = kategori_giderleri.get(kategori, 0) + tutar
    return gelir, gider, kategori_giderleri


def kategori_limit_yuzdesi(harcama, limit):
    return int(Decimal(harcama) * 100 / Decimal(limit)) if limit > 0 else 0


def kategori_limit_durumu(yuzde):
    if yuzde >= 100:
        return "doldu"
    if yuzde >= 85:
        return "yakin"
    return "normal"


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
        tutar_hucresi.setForeground(QColor(tema_rengi(renk)))
        tutar_hucresi.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        tablo.setItem(satir, 3, tutar_hucresi)


def kayit_indeksini_al(tablo, satir):
    tarih_hucresi = tablo.item(satir, 0)
    if tarih_hucresi is None:
        return None
    return tarih_hucresi.data(Qt.UserRole)


def islem_dugmelerini_bagla(pencere, gelir_gider, islemler, kategoriler, finans_kaydet, yenile):
    def kaydi_ekle(islem):
        islemler.insert(0, islem)
        if not finans_kaydet():
            return False
        yenile()
        return True

    def yeni_islem():
        form = islem_formunu_hazirla(pencere, kategoriler, finans_kaydet)
        sonuc = form.exec_()
        gelir_gider.kategorileri_guncelle()
        if sonuc == QDialog.Accepted:
            kaydi_ekle(form.yeni_islem)

    def hatirlatici_odemesi(kayit_indeksi):
        hatirlaticilar = pencere.hatirlaticilar
        if not 0 <= kayit_indeksi < len(hatirlaticilar.kayitlar):
            return
        kayit = hatirlaticilar.kayitlar[kayit_indeksi]
        if kayit.odendi:
            return

        form = islem_formunu_hazirla(pencere, kategoriler, finans_kaydet)
        form.odeme_icin_hazirla(kayit.baslik, odeme_kategorisi(kayit, kategoriler))
        sonuc = form.exec_()
        gelir_gider.kategorileri_guncelle()
        if sonuc == QDialog.Accepted and hatirlaticilar.odemeyi_tamamla(kayit_indeksi, kayit, form.yeni_islem[2]):
            kaydi_ekle(form.yeni_islem)
            hatirlaticilar.yenile()

    def kaydi_sil(kayit_indeksi):
        islemler.pop(kayit_indeksi)
        if finans_kaydet():
            yenile()

    def islemi_duzenle(tablo, satir):
        kayit_indeksi = kayit_indeksini_al(tablo, satir)
        if kayit_indeksi is None:
            return

        islem = islemler[kayit_indeksi]
        form = islem_formunu_hazirla(pencere, kategoriler, finans_kaydet)
        form.duzenlemeye_hazirla(islem)
        sonuc = form.exec_()
        gelir_gider.kategorileri_guncelle()

        if sonuc not in (QDialog.Accepted, form.SILME_ONAYLANDI):
            return
        if not 0 <= kayit_indeksi < len(islemler) or islemler[kayit_indeksi] is not islem:
            mesaj_goster(pencere, "İşlem güncellendi", "Son kayıtlar yüklendi. Düzenlemek istediğin işlemi yeniden aç.")
            return

        if sonuc == QDialog.Accepted:
            islemler[kayit_indeksi] = yildiz_durumunu_ayarla(form.yeni_islem, yildizli_mi(islem))
            if finans_kaydet():
                yenile()
        else:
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
        if finans_kaydet():
            gelir_gider.tabloyu_doldur()

    pencere.btnYeniIslem.clicked.connect(yeni_islem)
    pencere.hatirlaticilar.odeme_istendi.connect(hatirlatici_odemesi)
    gelir_gider.btnYeniIslemKaydet.clicked.connect(lambda: gelir_gider.yeni_islemi_kaydet(kaydi_ekle))
    pencere.tblSonIslemler.cellDoubleClicked.connect(
        lambda satir, _sutun: islemi_duzenle(pencere.tblSonIslemler, satir)
    )
    gelir_gider.duzenleme_istendi.connect(
        lambda satir: islemi_duzenle(gelir_gider.tblGelirGider, satir)
    )
    gelir_gider.silme_istendi.connect(islemi_sil)
    gelir_gider.yildiz_degistirme_istendi.connect(yildizi_degistir)
