from pathlib import Path
from unicodedata import combining, normalize

from PyQt5 import uic
from PyQt5.QtCore import QDate, Qt, pyqtSignal
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import (
    QHBoxLayout, QHeaderView, QMessageBox, QPushButton, QTableWidget, QToolButton, QWidget,
)

import islem_kaydi_simgeler_rc  # Açılır kutuların ok simgelerini yükler.
from islem_kaydi import islem_olustur
from islemler import islem_tarihi, tablo_satirlarini_yaz, tarih_sirasina_diz, yildizli_mi
from kategoriler import kategori_adlari, kategori_ekle


def arama_metni(metin):
    metin = normalize("NFKD", metin.casefold().replace("ı", "i"))
    return "".join(harf for harf in metin if not combining(harf))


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
    yeni_islem_kaydedildi = pyqtSignal(tuple)

    def __init__(self, islemler, kategoriler):
        super().__init__()
        self.islemler = islemler
        self.kategoriler = kategoriler
        self.aktif_filtre = None
        self.secilen_kategori = None

        ui_yolu = Path(__file__).with_suffix(".ui")
        uic.loadUi(str(ui_yolu), self)
        self.setAttribute(Qt.WA_StyledBackground)

        self.tablo_basligini_ayarla()
        self.filtre_tarihlerini_ayarla()
        self.dtYeniIslemTarihi.setDate(QDate.currentDate())
        self.kategorileri_guncelle()
        self.cmbFiltreTur.currentIndexChanged.connect(self.filtre_kategorilerini_guncelle)
        self.cmbFiltreKategori.currentIndexChanged.connect(self.kategori_secimini_hatirla)
        self.cmbFiltreKategori.activated.connect(self.kategori_eklemeyi_ac)
        self.btnFiltrele.clicked.connect(self.filtreyi_uygula)
        self.btnYeniGelir.toggled.connect(self.yeni_islem_kategorilerini_guncelle)
        self.btnYeniKategoriEkle.clicked.connect(self.formdan_kategori_ekle)
        self.btnYeniIslemKaydet.clicked.connect(self.yeni_islemi_kaydet)
        self.txtIslemAra.textChanged.connect(self.tabloyu_doldur)
        self.btnTarihSirasi.toggled.connect(self.tarih_sirasini_degistir)

    def tablo_basligini_ayarla(self):
        tablo = self.tblGelirGider
        baslik = tablo.horizontalHeader()
        baslik.setStretchLastSection(False)
        baslik.setSectionResizeMode(QHeaderView.Fixed)

        tablo.setColumnWidth(0, 92)  # Tarih
        tablo.setColumnWidth(2, 94)  # Kategori
        tablo.setColumnWidth(3, 90)  # Tutar
        tablo.setColumnWidth(4, 136)  # İşlem
        baslik.setSectionResizeMode(1, QHeaderView.Stretch)  # Açıklama

    def filtre_tarihlerini_ayarla(self):
        tarihler = [islem_tarihi(islem) for islem in self.islemler]
        bugun = QDate.currentDate()
        self.dtBaslangic.setDate(min(tarihler, default=bugun))
        self.dtBitis.setDate(max(tarihler, default=bugun))

    def kategorileri_guncelle(self):
        self.filtre_kategorilerini_guncelle()
        self.yeni_islem_kategorilerini_guncelle()

        if self.aktif_filtre is not None:
            baslangic, bitis, kategori, tur = self.aktif_filtre
            if kategori is not None and kategori not in kategori_adlari(self.kategoriler, tur):
                self.aktif_filtre = (baslangic, bitis, None, tur)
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
            kategori_ekle(self, self.kategoriler, self.filtre_turu())
            self.kategorileri_guncelle()

    def formdan_kategori_ekle(self):
        kategori = kategori_ekle(self, self.kategoriler, self.yeni_islem_turu())
        if kategori is not None:
            self.kategorileri_guncelle()
            self.cmbYeniKategori.setCurrentIndex(self.cmbYeniKategori.findData(kategori))

    def yeni_islemi_kaydet(self):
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

        self.yeni_islem_kaydedildi.emit(islem)
        self.txtYeniTutar.clear()
        self.txtYeniAciklama.clear()
        self.cmbYeniKategori.setCurrentIndex(0)
        self.dtYeniIslemTarihi.setDate(QDate.currentDate())
        self.lblYeniIslemDurumu.setText("İşlem kaydedildi.")

    def filtre_turu(self):
        if self.cmbFiltreTur.currentIndex() > 0:
            return self.cmbFiltreTur.currentText().lower()
        return None

    def filtreyi_uygula(self):
        baslangic = self.dtBaslangic.date()
        bitis = self.dtBitis.date()
        if baslangic > bitis:
            QMessageBox.warning(
                self, "Geçersiz tarih aralığı", "Başlangıç tarihi bitişten sonra olamaz."
            )
            return

        self.aktif_filtre = (baslangic, bitis, self.secilen_kategori, self.filtre_turu())
        self.tabloyu_doldur()

    def tarih_sirasini_degistir(self, eskiden_yeniye):
        metin = "En eski önce" if eskiden_yeniye else "En yeni önce"
        self.btnTarihSirasi.setText(metin)
        self.tabloyu_doldur()

    def tabloyu_doldur(self):
        kayitlar = tarih_sirasina_diz(self.islemler, not self.btnTarihSirasi.isChecked())
        if self.aktif_filtre is not None:
            baslangic, bitis, kategori, tur = self.aktif_filtre
            kayitlar = [
                (indeks, islem)
                for indeks, islem in kayitlar
                if baslangic <= islem_tarihi(islem) <= bitis
                and (kategori is None or islem[2] == kategori)
                and (tur is None or islem[3] == tur)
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
            sil_dugmesi.setFixedSize(32, 24)
            sil_dugmesi.clicked.connect(
                lambda _tiklandi, satir=satir: self.silme_istendi.emit(satir)
            )

            duzenle_dugmesi = QPushButton("Düzenle")
            duzenle_dugmesi.setObjectName("btnGelirGiderDuzenle")
            duzenle_dugmesi.setFixedSize(56, 24)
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
            yildiz_dugmesi.setFixedSize(26, 24)
            yildiz_dugmesi.clicked.connect(
                lambda _tiklandi, satir=satir: self.yildiz_degistirme_istendi.emit(satir)
            )

            yerlesim.addWidget(sil_dugmesi)
            yerlesim.addWidget(duzenle_dugmesi)
            yerlesim.addWidget(yildiz_dugmesi)

            tablo.setCellWidget(satir, 4, islem_alani)
