from decimal import Decimal
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QDate, QLocale, QSignalBlocker, Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QStatusBar,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from islemler import aylik_ozet, para_yazisi
from kategoriler import kategori_adlari, kategori_ekle


class ButceKategoriler(QWidget):
    kategoriler_degisti = pyqtSignal()

    def __init__(self, islemler, kategoriler):
        super().__init__()
        self.islemler = islemler
        self.kategoriler = kategoriler
        self.limitler = {}
        self.limit_taslaklari = {}
        self.turkce = QLocale(QLocale.Turkish, QLocale.Turkey)

        uic.loadUi(str(Path(__file__).with_suffix(".ui")), self)
        self.setAttribute(Qt.WA_StyledBackground)
        self.dtButceAyi.setLocale(self.turkce)
        self.dtButceAyi.setDate(QDate.currentDate())
        self.tblButce.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.lblSeciliKategori.setTextFormat(Qt.PlainText)
        self.spnKategoriLimiti.setLocale(self.turkce)
        self.spnKategoriLimiti.setGroupSeparatorShown(True)

        self.dtButceAyi.dateChanged.connect(self.yenile)
        self.cmbKategoriTuru.currentIndexChanged.connect(self.yenile)
        self.tblButce.itemSelectionChanged.connect(self.dugmeleri_guncelle)
        self.spnKategoriLimiti.valueChanged.connect(self.panel_limiti_degisti)
        self.btnKategoriEkle.clicked.connect(self.yeni_kategori)
        self.btnKategoriSil.clicked.connect(self.secili_kategoriyi_sil)
        self.btnButceLimiti.clicked.connect(self.limitleri_kaydet)
        self.dugmeleri_guncelle()

    def secili_satir(self):
        secim = self.tblButce.selectedItems()
        return secim[0].row() if secim else None

    def secili_kategori(self):
        satir = self.secili_satir()
        if satir is not None:
            return self.tblButce.item(satir, 0).text()
        return None

    def kategori_limiti(self, anahtar):
        return self.limit_taslaklari.get(anahtar, self.limitler.get(anahtar, 0))

    def panel_limiti_degisti(self, deger):
        satir = self.secili_satir()
        if satir is None or self.secili_tur() != "gider":
            return

        kategori = self.tblButce.item(satir, 0).text()
        anahtar = (*self.secili_donem(), kategori)
        limit = Decimal(str(deger))
        if limit == self.limitler.get(anahtar, 0):
            self.limit_taslaklari.pop(anahtar, None)
        else:
            self.limit_taslaklari[anahtar] = limit
        self.limit_satirini_guncelle(satir, limit)
        self.dugmeleri_guncelle()

    def dugmeleri_guncelle(self):
        kategori = self.secili_kategori()
        if kategori is None:
            self.lblSeciliKategori.setText("Kategori seçilmedi")
        else:
            self.lblSeciliKategori.setText(f"Seçili kategori: {kategori}")
        self.btnKategoriSil.setEnabled(kategori is not None)

        donem = self.secili_donem()
        gider_gorunumu = self.secili_tur() == "gider"
        limit_duzenlenebilir = gider_gorunumu and kategori is not None
        self.wgtKategoriLimiti.setEnabled(limit_duzenlenebilir)
        limit = float(self.kategori_limiti((*donem, kategori))) if limit_duzenlenebilir else 0
        if self.spnKategoriLimiti.value() != limit:
            with QSignalBlocker(self.spnKategoriLimiti):
                self.spnKategoriLimiti.setValue(limit)

        self.btnButceLimiti.setEnabled(
            gider_gorunumu
            and any(anahtar[:2] == donem for anahtar in self.limit_taslaklari)
        )

    def secili_tur(self):
        return self.cmbKategoriTuru.currentText().lower()

    def secili_donem(self):
        ay = self.dtButceAyi.date()
        return ay.year(), ay.month()

    def yenile(self):
        secili_kategori = self.secili_kategori()
        tur = self.secili_tur()
        gider_gorunumu = tur == "gider"
        adlar = kategori_adlari(self.kategoriler, tur)
        donem = self.secili_donem()
        _, _, harcamalar = aylik_ozet(self.islemler, self.dtButceAyi.date())
        tablo = self.tblButce
        tablo.setColumnHidden(1, not gider_gorunumu)
        tablo.setColumnHidden(2, not gider_gorunumu)
        self.dtButceAyi.setEnabled(gider_gorunumu)
        self.lblButceAyi.setEnabled(gider_gorunumu)
        self.btnButceLimiti.setVisible(gider_gorunumu)
        self.wgtKategoriLimiti.setVisible(gider_gorunumu)
        tablo.setRowCount(0)
        tablo.setRowCount(len(adlar))

        for satir, kategori in enumerate(adlar):
            kategori_hucresi = QTableWidgetItem(kategori)
            kategori_hucresi.setTextAlignment(Qt.AlignCenter)
            tablo.setItem(satir, 0, kategori_hucresi)

            if gider_gorunumu:
                anahtar = (*donem, kategori)
                harcama = harcamalar.get(kategori, 0)
                limit_hucresi = QTableWidgetItem()
                limit_hucresi.setTextAlignment(Qt.AlignCenter)
                limit_hucresi.setFlags(limit_hucresi.flags() & ~Qt.ItemIsEditable)
                limit_hucresi.setData(Qt.UserRole, harcama)
                tablo.setItem(satir, 1, limit_hucresi)
                tablo.setCellWidget(
                    satir, 2, self.harcama_hucresi_olustur(kategori, harcama)
                )
                self.limit_satirini_guncelle(satir, self.kategori_limiti(anahtar))

            if kategori == secili_kategori:
                tablo.selectRow(satir)

        self.dugmeleri_guncelle()

    def harcama_hucresi_olustur(self, kategori, harcama):
        tutar = para_yazisi(harcama)
        tutar_etiketi = QLabel(tutar)
        tutar_etiketi.setObjectName("lblHarcamaTutari")
        tutar_etiketi.setToolTip(tutar)

        cubuk = QProgressBar()
        cubuk.setRange(0, 100)
        cubuk.setTextVisible(False)
        cubuk.setAccessibleName(f"{kategori} bu ay harcanan {tutar}")
        cubuk.setToolTip(f"Bu ay harcanan {tutar}")

        yuzde_etiketi = QLabel()
        yuzde_etiketi.setObjectName("lblHarcamaYuzdesi")
        yuzde_etiketi.setProperty("limitAsildi", False)
        yuzde_etiketi.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        hucre = QWidget()
        yerlesim = QVBoxLayout(hucre)
        yerlesim.setContentsMargins(10, 3, 10, 3)
        yerlesim.setSpacing(2)
        yerlesim.addWidget(tutar_etiketi)

        cubuk_satiri = QHBoxLayout()
        cubuk_satiri.setSpacing(6)
        cubuk_satiri.addWidget(cubuk, 1, Qt.AlignVCenter)
        cubuk_satiri.addWidget(yuzde_etiketi)
        yerlesim.addLayout(cubuk_satiri)
        return hucre

    def limit_satirini_guncelle(self, satir, limit):
        limit_hucresi = self.tblButce.item(satir, 1)
        limit_hucresi.setText(para_yazisi(limit) if limit else "—")
        harcama = limit_hucresi.data(Qt.UserRole)
        harcama_hucresi = self.tblButce.cellWidget(satir, 2)
        cubuk = harcama_hucresi.findChild(QProgressBar)
        yuzde_etiketi = harcama_hucresi.findChild(QLabel, "lblHarcamaYuzdesi")
        yuzde = round(harcama / limit * 100) if limit else 0
        cubuk.setValue(min(yuzde, 100))
        yuzde_etiketi.setText(f"%{yuzde}" if limit else "—")

        limit_asildi = limit > 0 and harcama > limit
        if yuzde_etiketi.property("limitAsildi") != limit_asildi:
            yuzde_etiketi.setProperty("limitAsildi", limit_asildi)
            yuzde_etiketi.style().unpolish(yuzde_etiketi)
            yuzde_etiketi.style().polish(yuzde_etiketi)
            yuzde_etiketi.update()

    def yeni_kategori(self):
        tur = self.secili_tur()
        ad = kategori_ekle(self, self.kategoriler, tur, ad=self.txtKategoriAdi.text())
        if ad is not None:
            self.txtKategoriAdi.clear()
            self.yenile()
            self.tblButce.selectRow(kategori_adlari(self.kategoriler, tur).index(ad))
            self.kategoriler_degisti.emit()

    def secili_kategoriyi_sil(self):
        kategori = self.secili_kategori()
        if kategori is None:
            return
        tur = self.secili_tur()
        if any(islem[2] == kategori and islem[3] == tur for islem in self.islemler):
            QMessageBox.information(
                self, "Kategori silinemedi", "Bu kategori kayıtlı işlemlerde kullanılıyor."
            )
            return

        soru = f"“{kategori}” kategorisi silinsin mi?"
        if tur == "gider":
            soru = f"“{kategori}” kategorisi ve varsa limitleri silinsin mi?"
        cevap = QMessageBox.question(
            self, "Kategori Sil", soru,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if cevap == QMessageBox.Yes:
            self.kategoriler[kategori].remove(tur)
            if not self.kategoriler[kategori]:
                del self.kategoriler[kategori]
            if tur == "gider":
                for limitler in (self.limitler, self.limit_taslaklari):
                    for anahtar in list(limitler):
                        if anahtar[2] == kategori:
                            del limitler[anahtar]
            self.yenile()
            self.kategoriler_degisti.emit()

    def limitleri_kaydet(self):
        donem = self.secili_donem()
        for anahtar in list(self.limit_taslaklari):
            if anahtar[:2] != donem:
                continue

            limit = self.limit_taslaklari.pop(anahtar)
            if limit:
                self.limitler[anahtar] = limit
            else:
                self.limitler.pop(anahtar, None)

        self.dugmeleri_guncelle()
        durum_cubugu = self.window().findChild(QStatusBar)
        if durum_cubugu is not None:
            durum_cubugu.showMessage("Aylık limitler kaydedildi.", 2500)
