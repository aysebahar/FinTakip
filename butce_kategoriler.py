from decimal import Decimal
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QDate, QLocale, QSignalBlocker, Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QBoxLayout,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QStatusBar,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from arayuz_stili import kategori_uyari_stilini_uygula, mesaj_goster, onay_sor, temayi_uygula
from islemler import aylik_ozet, limit_kullanimi, para_yazisi
from kategoriler import kategori_adlari, kategori_ekle


class ButceKategoriler(QWidget):
    kategoriler_degisti = pyqtSignal()
    limitler_degisti = pyqtSignal()

    def __init__(self, islemler, kategoriler, limitler, finans_kaydet):
        super().__init__()
        self.islemler = islemler
        self.kategoriler = kategoriler
        self.limitler = limitler
        self.finans_kaydet = finans_kaydet
        self.limit_taslaklari = {}
        self.turkce = QLocale(QLocale.Turkish, QLocale.Turkey)

        uic.loadUi(str(Path(__file__).with_suffix(".ui")), self)
        self.setAttribute(Qt.WA_StyledBackground)
        temayi_uygula(self)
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
        self.btnLimitleriKopyala.clicked.connect(self.onceki_ayin_limitlerini_kopyala)
        self.btnButceLimiti.clicked.connect(self.limitleri_kaydet)
        self.dugmeleri_guncelle()

    def boyutu_uygula(self, pencere_genisligi, kenar_boslugu):
        dar = pencere_genisligi < 1030
        genis = pencere_genisligi >= 1440
        self.lytSayfa.setContentsMargins(kenar_boslugu, 3, kenar_boslugu, 24)
        temayi_uygula(self, genis)
        if getattr(self, "_yerlesim_modu", None) == (dar, genis):
            return

        self._yerlesim_modu = dar, genis
        self.lytButceTabloSatiri.setDirection(QBoxLayout.TopToBottom if dar else QBoxLayout.LeftToRight)
        form_genisligi = 370 if genis else 295
        self.frmKategoriYonetimi.setMinimumWidth(0 if dar else form_genisligi)
        self.frmKategoriYonetimi.setMaximumWidth(16777215 if dar else form_genisligi)
        self.lytButceTabloSatiri.setAlignment(self.frmKategoriYonetimi, Qt.Alignment() if dar else Qt.AlignTop)
        self.tblButce.setFixedHeight(425 if genis else 335)
        self.tblButce.verticalHeader().setDefaultSectionSize(60 if genis else 49)

    def secili_satir(self):
        secim = self.tblButce.selectedItems()
        return secim[0].row() if secim else None

    def secili_kategori(self):
        satir = self.secili_satir()
        if satir is not None:
            return self.tblButce.item(satir, 0).text()
        return None

    def kategoriyi_sec(self, kategori):
        for satir in range(self.tblButce.rowCount()):
            hucre = self.tblButce.item(satir, 0)
            if hucre.text() == kategori:
                self.tblButce.selectRow(satir)
                self.tblButce.scrollToItem(hucre)
                self.scrButce.ensureWidgetVisible(self.tblButce)
                return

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

        self.btnLimitleriKopyala.setEnabled(gider_gorunumu and bool(self.kopyalanabilir_limitler()))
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
        for anahtar in list(self.limit_taslaklari):
            if "gider" not in self.kategoriler.get(anahtar[2], ()):
                del self.limit_taslaklari[anahtar]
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
        self.btnLimitleriKopyala.setVisible(gider_gorunumu)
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
        ipucu = f"Harcanan {tutar}"
        tutar_etiketi = QLabel(tutar)
        tutar_etiketi.setObjectName("lblHarcamaTutari")
        tutar_etiketi.setToolTip(ipucu)

        cubuk = QProgressBar()
        cubuk.setRange(0, 100)
        cubuk.setTextVisible(False)
        cubuk.setAccessibleName(f"{kategori} harcaması {tutar}")
        cubuk.setToolTip(ipucu)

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
        yuzde, durum = limit_kullanimi(harcama, limit)
        cubuk.setValue(min(yuzde, 100))
        yuzde_etiketi.setText(f"%{yuzde}" if limit else "—")

        for gosterge in (yuzde_etiketi, cubuk):
            kategori_uyari_stilini_uygula(gosterge, durum)

    def yeni_kategori(self):
        tur = self.secili_tur()
        ad = kategori_ekle(self, self.kategoriler, tur, ad=self.txtKategoriAdi.text())
        if ad is not None and self.finans_kaydet():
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
            mesaj_goster(
                self, "Kategori silinemedi", "Bu kategori kayıtlı işlemlerde kullanılıyor."
            )
            return

        soru = f"“{kategori}” kategorisi silinsin mi?"
        if tur == "gider":
            soru = f"“{kategori}” kategorisi ve varsa limitleri silinsin mi?"
        if onay_sor(self, "Kategori Sil", soru):
            self.kategoriler[kategori].remove(tur)
            if not self.kategoriler[kategori]:
                del self.kategoriler[kategori]
            if tur == "gider":
                for anahtar in list(self.limitler):
                    if anahtar[2] == kategori:
                        del self.limitler[anahtar]
            if not self.finans_kaydet():
                return
            if tur == "gider":
                for anahtar in list(self.limit_taslaklari):
                    if anahtar[2] == kategori:
                        del self.limit_taslaklari[anahtar]
            self.yenile()
            self.kategoriler_degisti.emit()
            if tur == "gider":
                self.limitler_degisti.emit()

    def kopyalanabilir_limitler(self):
        onceki_ay = self.dtButceAyi.date().addMonths(-1)
        kaynak_donem = (onceki_ay.year(), onceki_ay.month())
        donem = self.secili_donem()
        return {
            (*donem, kategori): limit
            for (yil, ay, kategori), limit in self.limitler.items()
            if (yil, ay) == kaynak_donem
            and limit > 0
            and "gider" in self.kategoriler.get(kategori, ())
            and (*donem, kategori) not in self.limitler
            and (*donem, kategori) not in self.limit_taslaklari
        }

    def onceki_ayin_limitlerini_kopyala(self):
        limitler = self.kopyalanabilir_limitler()
        if not limitler:
            return
        self.limit_taslaklari.update(limitler)
        self.yenile()
        durum_cubugu = self.window().findChild(QStatusBar)
        if durum_cubugu is not None:
            durum_cubugu.showMessage("Limitler taslağa kopyalandı. Kaydetmek için Limitleri Kaydet'e bas.", 4500)

    def limitleri_kaydet(self):
        donem = self.secili_donem()
        taslaklar = {anahtar: limit for anahtar, limit in self.limit_taslaklari.items() if anahtar[:2] == donem}
        for anahtar, limit in taslaklar.items():
            if limit:
                self.limitler[anahtar] = limit
            else:
                self.limitler.pop(anahtar, None)
        if not self.finans_kaydet():
            return
        for anahtar in taslaklar:
            del self.limit_taslaklari[anahtar]

        self.dugmeleri_guncelle()
        durum_cubugu = self.window().findChild(QStatusBar)
        if durum_cubugu is not None:
            durum_cubugu.showMessage("Aylık limitler kaydedildi.", 2500)
        self.limitler_degisti.emit()

    def oturumu_sifirla(self):
        self.limit_taslaklari.clear()
        self.txtKategoriAdi.clear()
        self.tblButce.clearSelection()
        with QSignalBlocker(self.dtButceAyi), QSignalBlocker(self.cmbKategoriTuru):
            self.dtButceAyi.setDate(QDate.currentDate())
            self.cmbKategoriTuru.setCurrentText("Gider")
