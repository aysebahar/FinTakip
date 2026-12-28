from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QDate, QLocale
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QProgressBar,
    QVBoxLayout,
)

from hatirlaticilar import Hatirlaticilar
from islemler import para_yazisi, tablo_satirlarini_yaz, tarih_sirasina_diz


DOSYA_KLASORU = Path(__file__).resolve().parent

class GostergePaneli(QMainWindow):
    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        govde = self.lytPanelGovde
        if olay.size().width() < 1040:
            yon = QBoxLayout.TopToBottom
        else:
            yon = QBoxLayout.LeftToRight

        if govde.direction() != yon:
            govde.setDirection(yon)
            self.lytIcerik.invalidate()
            self.frmIcerik.updateGeometry()


def pencereyi_hazirla():
    pencere = uic.loadUi(str(DOSYA_KLASORU / "gosterge_paneli.ui"), GostergePaneli())
    tablo = pencere.tblSonIslemler

    tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
    
    kaydirma_stili = (DOSYA_KLASORU / "kaydirma.qss").read_text(encoding="utf-8")
    tablo.verticalScrollBar().setStyleSheet(kaydirma_stili)
    tablo.verticalHeader().hide()
    tablo.setShowGrid(False)
    tablo.setAlternatingRowColors(True)

    baslik = tablo.horizontalHeader()
    baslik.setStretchLastSection(False)
    baslik.setSectionResizeMode(QHeaderView.Fixed)
    tablo.setColumnWidth(0, 88)  # Tarih
    tablo.setColumnWidth(2, 86)  # Kategori
    tablo.setColumnWidth(3, 86)  # Tutar
    baslik.setSectionResizeMode(1, QHeaderView.Stretch)  # Açıklama

    grafik_duzeni = QVBoxLayout(pencere.wgtHarcamaGrafigi)
    grafik_duzeni.setContentsMargins(0, 0, 0, 0)

    pencere.hatirlaticilar = Hatirlaticilar(pencere)
    return pencere


def yenile(pencere, islemler):
    turkce = QLocale(QLocale.Turkish, QLocale.Turkey)
    pencere.lblPanelTarihi.setText(turkce.toString(QDate.currentDate(), "d MMMM yyyy, dddd"))

    gider, kategori_toplamlari = ozet_kartlarini_guncelle(pencere, islemler)
    son_islemler = tarih_sirasina_diz(islemler)[:5]
    tablo_satirlarini_yaz(pencere.tblSonIslemler, son_islemler)
    harcama_grafigini_guncelle(pencere, gider, kategori_toplamlari)


def ozet_kartlarini_guncelle(pencere, islemler):
    gelir = 0
    gider = 0
    kategori_toplamlari = {}

    for islem in islemler:
        kategori, tur, tutar = islem[2:5]
        if tur == "gelir":
            gelir += tutar
        elif tur == "gider":
            gider += tutar
            # Kategori ilk kez görülüyorsa önceki toplam sıfırdır.
            onceki_toplam = kategori_toplamlari.get(kategori, 0)
            kategori_toplamlari[kategori] = onceki_toplam + tutar

    bakiye = gelir - gider
    pencere.lblGelirTutar.setText(para_yazisi(gelir))
    pencere.lblGiderTutar.setText(para_yazisi(gider))
    pencere.lblBakiyeTutar.setText(para_yazisi(bakiye))
    return gider, kategori_toplamlari


def harcama_grafigini_guncelle(pencere, gider, kategori_toplamlari):
    grafik_duzeni = pencere.wgtHarcamaGrafigi.layout()
    # Yeni değerleri çizmeye başlamadan önce eski etiketleri ve çubukları kaldır.
    while grafik_duzeni.count() > 0:
        eski_oge = grafik_duzeni.takeAt(0)
        eski_widget = eski_oge.widget()
        eski_widget.hide()
        eski_widget.deleteLater()

    if gider <= 0:
        return

    for kategori, tutar in kategori_toplamlari.items():
        grafik_duzeni.addWidget(QLabel(f"{kategori} · {para_yazisi(tutar)}"))

        yuzde = round(tutar / gider * 100)
        cubuk = QProgressBar()
        cubuk.setRange(0, 100)
        cubuk.setValue(yuzde)
        cubuk.setTextVisible(False)
        cubuk.setFixedHeight(10)
        cubuk.setStyleSheet(
            "QProgressBar { background: #F3E8EF; border-radius: 5px; }"
            "QProgressBar::chunk { background: #C47E9E; border-radius: 5px; }"
        )
        grafik_duzeni.addWidget(cubuk)
