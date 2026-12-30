from decimal import Decimal
from pathlib import Path
import re

from PyQt5 import uic
from PyQt5.QtCore import QDate
from PyQt5.QtWidgets import QDialog, QMessageBox

import islem_kaydi_simgeler_rc  # Ok simgelerini Qt kaynaklarına kaydeder.
from arayuz_stili import mesaj_goster, onay_sor, temayi_uygula
from kategoriler import kategori_adlari, kategori_ekle, kategorileri_hazirla


def tutari_oku(metin):
    metin = metin.strip()
    if re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", metin):
        metin = metin.replace(".", "")
    elif not re.fullmatch(r"[+-]?(?:\d+(?:[.,]\d{1,2})?|[.,]\d{1,2})", metin):
        raise ValueError("Tutarı en fazla iki ondalık basamakla gir. Örn. 1.250,50.")
    return Decimal(metin.replace(",", "."))


def islem_olustur(tarih, aciklama, kategori, tur, tutar_metni):
    tutar = tutari_oku(tutar_metni)
    if tutar <= 0:
        raise ValueError("Tutar sıfırdan büyük olmalı.")
    if not kategori:
        raise ValueError("Bir kategori seç.")

    return (tarih.toString("dd.MM.yyyy"), aciklama.strip(), kategori, tur.lower(), tutar)


def silme_onaylandi_mi(ebeveyn):
    return onay_sor(ebeveyn, "İşlemi Sil", "Bu işlemi silmek istediğine emin misin?")


class IslemFormu(QDialog):
    SILME_ONAYLANDI = 2
    def __init__(self, ebeveyn=None, kategoriler=None, finans_kaydet=None):
        super().__init__(ebeveyn)
        self.yeni_islem = None
        self.kategoriler = kategorileri_hazirla() if kategoriler is None else kategoriler
        self.finans_kaydet = finans_kaydet

        ui_yolu = Path(__file__).resolve().with_suffix(".ui")
        uic.loadUi(str(ui_yolu), self)
        self.dtIslemTarihi.setDate(QDate.currentDate())
        self.kategori_bos_secimi = self.cmbKategori.itemText(0)
        self.kategorileri_guncelle()

        self.cmbIslemTuru.currentIndexChanged.connect(self.kategorileri_guncelle)
        self.btnKategoriEkle.clicked.connect(self.kategori_ekle)
        self.btnIslemKaydet.clicked.connect(self.kaydet)
        self.btnIslemSil.hide() #yalnızca düzenleme modunda gösterilecek.
        self.btnIslemSil.clicked.connect(self.silme_onayi_al)

    def showEvent(self, olay):
        super().showEvent(olay)
        temayi_uygula(self, zorla=True)

    def kategorileri_guncelle(self):
        kutu = self.cmbKategori
        secilen = kutu.currentData()
        kutu.clear()
        kutu.addItem(self.kategori_bos_secimi)
        tur = self.cmbIslemTuru.currentText().lower()
        for ad in kategori_adlari(self.kategoriler, tur):
            kutu.addItem(ad, ad)
        kutu.setCurrentIndex(max(0, kutu.findData(secilen)))

    def kategori_ekle(self):
        ad = kategori_ekle(self, self.kategoriler, self.cmbIslemTuru.currentText().lower())
        if ad is not None:
            if self.finans_kaydet is not None:
                self.finans_kaydet()
            self.kategorileri_guncelle()
            self.cmbKategori.setCurrentIndex(max(0, self.cmbKategori.findData(ad)))

    def odeme_icin_hazirla(self, aciklama, kategori):
        self.setWindowTitle("Hatırlatıcı Ödemesi")
        self.lblYeniIslemBaslik.setText("Hatırlatıcı ödemesi")
        self.cmbIslemTuru.setCurrentText("Gider")
        self.cmbIslemTuru.setEnabled(False)
        self.txtAciklama.setText(aciklama)
        self.cmbKategori.setCurrentIndex(max(0, self.cmbKategori.findData(kategori)))
        self.txtTutar.setFocus()

    def duzenlemeye_hazirla(self, islem):
        tarih, aciklama, kategori, tur, tutar = islem[:5]

        self.setWindowTitle("İşlemi Düzenle")
        self.lblYeniIslemBaslik.setText("İşlemi düzenle")

        self.btnIslemSil.show()  # Düzenleme modunda silme butonunu göster.

        self.cmbIslemTuru.setCurrentText(tur.capitalize())
        self.txtTutar.setText(str(tutar).replace(".", ","))
        self.dtIslemTarihi.setDate(QDate.fromString(tarih, "dd.MM.yyyy"))
        self.txtAciklama.setText(aciklama)

        if self.cmbKategori.findData(kategori) == -1:
            self.cmbKategori.addItem(kategori, kategori)
        self.cmbKategori.setCurrentIndex(self.cmbKategori.findData(kategori))

    def kaydet(self):
        kategori = self.cmbKategori.currentData()
        try:
            self.yeni_islem = islem_olustur(
                self.dtIslemTarihi.date(),
                self.txtAciklama.text(),
                kategori,
                self.cmbIslemTuru.currentText(),
                self.txtTutar.text(),
            )
        except ValueError as hata:
            mesaj_goster(self, "İşlem kaydedilemedi", str(hata), QMessageBox.Warning)
            return

        self.accept()

    def silme_onayi_al(self):
        if silme_onaylandi_mi(self):
            self.done(self.SILME_ONAYLANDI)


def islem_formunu_hazirla(ebeveyn=None, kategoriler=None, finans_kaydet=None):
    return IslemFormu(ebeveyn, kategoriler, finans_kaydet)
