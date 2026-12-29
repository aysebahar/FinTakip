from decimal import Decimal
from pathlib import Path
from typing import NamedTuple, Optional

from PyQt5 import uic
from PyQt5.QtCore import QDate, QSignalBlocker, Qt, pyqtSignal
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import (
    QBoxLayout, QHBoxLayout, QHeaderView, QMessageBox, QPushButton, QTableWidget, QToolButton, QWidget,
)

import islem_kaydi_simgeler_rc  # Açılır kutuların ok simgelerini yükler.
from arayuz_stili import mesaj_goster, temayi_uygula
from islem_kaydi import islem_olustur, tutari_oku
from islemler import islem_tarihi, tablo_satirlarini_yaz, tarih_sirasina_diz, yildizli_mi
from kategoriler import arama_metni, kategori_adlari, kategori_ekle


class IslemFiltresi(NamedTuple):
    baslangic: QDate
    bitis: QDate
    kategori: Optional[str]
    tur: Optional[str]
    en_az: Optional[Decimal]
    en_cok: Optional[Decimal]

    def uyuyor_mu(self, islem):
        return (
            self.baslangic <= islem_tarihi(islem) <= self.bitis
            and (self.kategori is None or islem[2] == self.kategori)
            and (self.tur is None or islem[3] == self.tur)
            and (self.en_az is None or islem[4] >= self.en_az)
            and (self.en_cok is None or islem[4] <= self.en_cok)
        )


class IslemTablosu(QTableWidget):
    def paintEvent(self, olay):
        super().paintEvent(olay)

        satir = self.rowCount()
        y = 0
        if satir:
            y = self.rowViewportPosition(satir - 1) + self.rowHeight(satir - 1)

        alan = self.viewport()
        if y >= alan.height():
            return

        # Son kaydın altına tablonun boş satırlarını çiz.
        satir_yuksekligi = self.verticalHeader().defaultSectionSize()
        palet = self.palette()
        cizici = QPainter(alan)
        cizici.setClipRegion(olay.region())
        while y < alan.height():
            renk = palet.alternateBase() if satir % 2 else palet.base()
            cizici.fillRect(0, y, alan.width(), satir_yuksekligi, renk)
            y += satir_yuksekligi
            satir += 1
        cizici.end()


class GelirGider(QWidget):
    duzenleme_istendi = pyqtSignal(int)
    silme_istendi = pyqtSignal(int)
    yildiz_degistirme_istendi = pyqtSignal(int)
    def __init__(self, islemler, kategoriler, finans_kaydet):
        super().__init__()
        self.islemler = islemler
        self.kategoriler = kategoriler
        self.finans_kaydet = finans_kaydet
        self.aktif_filtre = None
        self.secilen_kategori = None

        ui_yolu = Path(__file__).with_suffix(".ui")
        uic.loadUi(str(ui_yolu), self)
        self.setAttribute(Qt.WA_StyledBackground)
        temayi_uygula(self)

        self.tablo_basligini_ayarla()
        self.filtre_tarihlerini_ayarla()
        self.dtYeniIslemTarihi.setDate(QDate.currentDate())
        self.kategorileri_guncelle()
        self.cmbFiltreTur.currentIndexChanged.connect(self.filtre_kategorilerini_guncelle)
        self.cmbFiltreKategori.currentIndexChanged.connect(self.kategori_secimini_hatirla)
        self.cmbFiltreKategori.activated.connect(self.kategori_eklemeyi_ac)
        self.btnFiltrele.clicked.connect(self.filtreyi_uygula)
        self.btnFiltreTemizle.clicked.connect(self.filtreyi_temizle)
        self.btnYeniGelir.toggled.connect(self.yeni_islem_kategorilerini_guncelle)
        self.btnYeniKategoriEkle.clicked.connect(self.formdan_kategori_ekle)
        self.txtIslemAra.textChanged.connect(self.tabloyu_doldur)
        self.btnTarihSirasi.toggled.connect(self.tarih_sirasini_degistir)

    def tablo_basligini_ayarla(self):
        tablo = self.tblGelirGider
        baslik = tablo.horizontalHeader()
        baslik.setStretchLastSection(False)
        baslik.setSectionResizeMode(QHeaderView.Fixed)

        baslik.setSectionResizeMode(1, QHeaderView.Stretch)  # Açıklama

    def boyutu_uygula(self, pencere_genisligi, kenar_boslugu):
        dar = pencere_genisligi < 1080
        genis = pencere_genisligi >= 1440
        self.verticalLayout.setContentsMargins(kenar_boslugu, 3, kenar_boslugu, 24)
        temayi_uygula(self, genis)
        if dar:
            self.frmYeniIslemAlani.setMinimumWidth(0)
            self.frmYeniIslemAlani.setMaximumWidth(16777215)
        else:
            if genis:
                form_genisligi = min(400, 320 + (pencere_genisligi - 1440) // 6)
            else:
                form_genisligi = min(310, 270 + (pencere_genisligi - 1080) // 4)
            self.frmYeniIslemAlani.setFixedWidth(form_genisligi)
        if getattr(self, "_yerlesim_modu", None) == (dar, genis):
            return

        self._yerlesim_modu = dar, genis
        self.horizontalLayout.setDirection(QBoxLayout.TopToBottom if dar else QBoxLayout.LeftToRight)
        self.horizontalLayout.setAlignment(self.frmYeniIslemAlani, Qt.Alignment() if dar else Qt.AlignTop)
        self.verticalLayout_3.setSpacing(12 if genis else 9)
        self.tblGelirGider.setMinimumHeight(370 if genis else 290)
        self.tblGelirGider.verticalHeader().setDefaultSectionSize(47 if genis else 40)
        if dar:
            sutun_genislikleri = (78, 68, 76, 121)
        elif genis:
            sutun_genislikleri = (110, 134, 116, 168)
        else:
            sutun_genislikleri = (88, 80, 82, 128)
        for sutun, genislik in zip((0, 2, 3, 4), sutun_genislikleri):
            self.tblGelirGider.setColumnWidth(sutun, genislik)
        self.filtre_yerlesimini_ayarla(dar)

    def filtre_yerlesimini_ayarla(self, dar):
        izgara = self.gridLayout
        alanlar = (
            (self.lblFiltreBaslangic, self.dtBaslangic),
            (self.lblFiltreBitis, self.dtBitis),
            (self.lblFiltreKategori, self.cmbFiltreKategori),
            (self.lblFiltreTur, self.cmbFiltreTur),
            (self.lblFiltreMinTutar, self.txtFiltreMinTutar),
            (self.lblFiltreMaxTutar, self.txtFiltreMaxTutar),
        )
        sutun_sayisi = 2 if dar else 4
        for sira, (etiket, alan) in enumerate(alanlar):
            izgara.removeWidget(etiket)
            izgara.removeWidget(alan)
            satir, sutun = sira // sutun_sayisi * 2, sira % sutun_sayisi
            izgara.addWidget(etiket, satir, sutun)
            izgara.addWidget(alan, satir + 1, sutun)
        izgara.removeWidget(self.btnFiltrele)
        izgara.removeWidget(self.btnFiltreTemizle)
        if dar:
            izgara.addWidget(self.btnFiltreTemizle, 6, 0)
            izgara.addWidget(self.btnFiltrele, 6, 1)
        else:
            izgara.addWidget(self.btnFiltreTemizle, 3, 2)
            izgara.addWidget(self.btnFiltrele, 3, 3)
        for sutun in range(5):
            izgara.setColumnStretch(sutun, int(sutun < sutun_sayisi))

    def filtre_tarihlerini_ayarla(self):
        bugun = QDate.currentDate()
        tarihler = [bugun, *(islem_tarihi(islem) for islem in self.islemler)]
        tarihler = [tarih for tarih in tarihler if tarih.isValid()]
        self.dtBaslangic.setDate(min(tarihler))
        self.dtBitis.setDate(max(tarihler))

    def kategorileri_guncelle(self):
        self.filtre_kategorilerini_guncelle()
        self.yeni_islem_kategorilerini_guncelle()

        if self.aktif_filtre is not None:
            kategori, tur = self.aktif_filtre.kategori, self.aktif_filtre.tur
            if kategori is not None and kategori not in kategori_adlari(self.kategoriler, tur):
                self.aktif_filtre = self.aktif_filtre._replace(kategori=None)
                self.tabloyu_doldur()

    def filtre_kategorilerini_guncelle(self):
        tur = self.filtre_turu()
        if self.secilen_kategori not in kategori_adlari(self.kategoriler, tur):
            self.secilen_kategori = None
        self.kategori_kutusunu_doldur(
            self.cmbFiltreKategori, "Tümü", self.secilen_kategori,
            yeni_kategori_secimi=True, tur=tur,
        )

    def yeni_islem_turu(self):
        return "gelir" if self.btnYeniGelir.isChecked() else "gider"

    def yeni_islem_kategorilerini_guncelle(self):
        kutu = self.cmbYeniKategori
        self.kategori_kutusunu_doldur(
            kutu, "Kategori seç", kutu.currentData(), tur=self.yeni_islem_turu()
        )

    def kategori_kutusunu_doldur(
        self, kutu, ilk_secenek, secilen, yeni_kategori_secimi=False, tur=None
    ):
        onceki_durum = kutu.blockSignals(True)
        kutu.clear()
        kutu.addItem(ilk_secenek)
        for kategori in kategori_adlari(self.kategoriler, tur):
            kutu.addItem(kategori, kategori)
        if yeni_kategori_secimi:
            kutu.addItem("+ Yeni kategori…")

        sira = kutu.findData(secilen)
        kutu.setCurrentIndex(max(0, sira))
        kutu.blockSignals(onceki_durum)

    def kategori_secimini_hatirla(self, sira):
        kutu = self.cmbFiltreKategori
        if 0 <= sira < kutu.count() - 1:
            self.secilen_kategori = kutu.itemData(sira)

    def kategori_eklemeyi_ac(self, sira):
        if sira == self.cmbFiltreKategori.count() - 1:
            if kategori_ekle(self, self.kategoriler, self.filtre_turu()) is not None:
                self.finans_kaydet()
            self.kategorileri_guncelle()

    def formdan_kategori_ekle(self):
        kategori = kategori_ekle(self, self.kategoriler, self.yeni_islem_turu())
        if kategori is not None and self.finans_kaydet():
            self.kategorileri_guncelle()
            self.cmbYeniKategori.setCurrentIndex(self.cmbYeniKategori.findData(kategori))

    def yeni_islemi_kaydet(self, kaydi_ekle):
        tur = self.yeni_islem_turu()
        try:
            islem = islem_olustur(
                self.dtYeniIslemTarihi.date(),
                self.txtYeniAciklama.text(),
                self.cmbYeniKategori.currentData(),
                tur,
                self.txtYeniTutar.text(),
            )
        except ValueError as hata:
            self.lblYeniIslemDurumu.setText(str(hata))
            return

        if not kaydi_ekle(islem):
            return
        self.yeni_islem_formunu_temizle()
        self.lblYeniIslemDurumu.setText("İşlem kaydedildi.")

    def yeni_islem_formunu_temizle(self):
        self.txtYeniTutar.clear()
        self.txtYeniAciklama.clear()
        self.cmbYeniKategori.setCurrentIndex(0)
        self.dtYeniIslemTarihi.setDate(QDate.currentDate())
        self.lblYeniIslemDurumu.clear()

    def oturumu_sifirla(self):
        self.filtreyi_temizle()
        self.btnYeniGider.setChecked(True)
        self.yeni_islem_formunu_temizle()

    def filtre_turu(self):
        if self.cmbFiltreTur.currentIndex() > 0:
            return self.cmbFiltreTur.currentText().lower()
        return None

    def filtreyi_uygula(self):
        baslangic = self.dtBaslangic.date()
        bitis = self.dtBitis.date()
        if baslangic > bitis:
            mesaj_goster(
                self, "Geçersiz tarih aralığı", "Başlangıç tarihi bitişten sonra olamaz.", QMessageBox.Warning
            )
            return

        try:
            alt_metin = self.txtFiltreMinTutar.text().strip()
            ust_metin = self.txtFiltreMaxTutar.text().strip()
            en_az = tutari_oku(alt_metin) if alt_metin else None
            en_cok = tutari_oku(ust_metin) if ust_metin else None
            if any(tutar is not None and tutar < 0 for tutar in (en_az, en_cok)):
                raise ValueError("Filtre tutarları sıfır veya daha büyük olmalı.")
            if en_az is not None and en_cok is not None and en_az > en_cok:
                raise ValueError("En düşük tutar, en yüksek tutardan büyük olamaz.")
        except ValueError as hata:
            mesaj_goster(self, "Geçersiz tutar aralığı", str(hata), QMessageBox.Warning)
            return

        self.aktif_filtre = IslemFiltresi(baslangic, bitis, self.secilen_kategori, self.filtre_turu(), en_az, en_cok)
        self.tabloyu_doldur()

    def filtreyi_temizle(self):
        self.aktif_filtre = None
        self.secilen_kategori = None
        self.cmbFiltreTur.setCurrentIndex(0)
        self.filtre_kategorilerini_guncelle()
        self.filtre_tarihlerini_ayarla()
        self.txtFiltreMinTutar.clear()
        self.txtFiltreMaxTutar.clear()
        with QSignalBlocker(self.txtIslemAra):
            self.txtIslemAra.clear()
        self.tabloyu_doldur()

    def tarih_sirasini_degistir(self, eskiden_yeniye):
        metin = "En eski önce" if eskiden_yeniye else "En yeni önce"
        self.btnTarihSirasi.setText(metin)
        self.tabloyu_doldur()

    def tabloyu_doldur(self):
        kayitlar = tarih_sirasina_diz(self.islemler, not self.btnTarihSirasi.isChecked())
        if self.aktif_filtre is not None:
            kayitlar = [
                (indeks, islem)
                for indeks, islem in kayitlar
                if self.aktif_filtre.uyuyor_mu(islem)
            ]

        kelimeler = arama_metni(self.txtIslemAra.text()).split()
        if kelimeler:
            eslesen_kayitlar = []
            for indeks, islem in kayitlar:
                metin = arama_metni(" ".join(islem[1:4]))
                if all(kelime in metin for kelime in kelimeler):
                    eslesen_kayitlar.append((indeks, islem))
            kayitlar = eslesen_kayitlar

        # Yıldızlı ve yıldızsız grupların kendi tarih sırasını koru.
        kayitlar.sort(key=lambda kayit: yildizli_mi(kayit[1]), reverse=True)
        tablo = self.tblGelirGider
        tablo_satirlarini_yaz(tablo, kayitlar)
        for satir, (_, islem) in enumerate(kayitlar):
            islem_alani = QWidget()
            yerlesim = QHBoxLayout(islem_alani)
            yerlesim.setContentsMargins(3, 0, 3, 0)
            yerlesim.setSpacing(3)

            sil_dugmesi = QPushButton("Sil")
            sil_dugmesi.setObjectName("btnGelirGiderSil")
            sil_dugmesi.setProperty("finDugme", "sil")
            sil_dugmesi.clicked.connect(
                lambda _tiklandi, satir=satir: self.silme_istendi.emit(satir)
            )

            duzenle_dugmesi = QPushButton("Düzenle")
            duzenle_dugmesi.setObjectName("btnGelirGiderDuzenle")
            duzenle_dugmesi.clicked.connect(
                lambda _tiklandi, satir=satir: self.duzenleme_istendi.emit(satir)
            )

            yildiz_dugmesi = QToolButton()
            yildizli = yildizli_mi(islem)
            yildiz_dugmesi.setObjectName("btnGelirGiderYildiz")
            yildiz_dugmesi.setCheckable(True)
            yildiz_dugmesi.setChecked(yildizli)
            yildiz_dugmesi.setText("★" if yildizli else "☆")
            yildiz_eylemi = "Yıldızı kaldır" if yildizli else "İşlemi yıldızla"
            yildiz_dugmesi.setToolTip(yildiz_eylemi)
            yildiz_dugmesi.setAccessibleName(yildiz_eylemi)
            yildiz_dugmesi.clicked.connect(
                lambda _tiklandi, satir=satir: self.yildiz_degistirme_istendi.emit(satir)
            )

            yerlesim.addWidget(sil_dugmesi)
            yerlesim.addWidget(duzenle_dugmesi)
            yerlesim.addWidget(yildiz_dugmesi)

            tablo.setCellWidget(satir, 4, islem_alani)
