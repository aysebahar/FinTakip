from decimal import Decimal, InvalidOperation
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QDate
from PyQt5.QtWidgets import QDialog, QMessageBox

import islem_kaydi_simgeler_rc  # Ok simgelerini Qt kaynaklarına kaydeder.
from kategoriler import kategori_adlari, kategori_ekle, kategorileri_hazirla


def islem_olustur(tarih, aciklama, kategori, tur, tutar_metni):
    try:
        tutar = Decimal(tutar_metni.strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError("Örneğin 250,50 gibi bir tutar gir.") from None

    if not tutar.is_finite() or tutar <= 0:
        raise ValueError("Tutar sıfırdan büyük olmalı.")
    if not kategori:
        raise ValueError("Bir kategori seç.")

    return (tarih.toString("dd.MM.yyyy"), aciklama.strip(), kategori, tur.lower(), tutar)


def silme_onaylandi_mi(ebeveyn):
    cevap = QMessageBox.question(
        ebeveyn,
        "İşlemi Sil",
        "Bu işlemi silmek istediğine emin misin?",
        QMessageBox.Yes | QMessageBox.No,
        QMessageBox.No,
    )
    return cevap == QMessageBox.Yes


class IslemFormu(QDialog):
    SILME_ONAYLANDI = 2
    def __init__(self, ebeveyn=None, kategoriler=None):
        super().__init__(ebeveyn)
        self.yeni_islem = None
        self.kategoriler = kategorileri_hazirla() if kategoriler is None else kategoriler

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
            self.kategorileri_guncelle()
            self.cmbKategori.setCurrentIndex(self.cmbKategori.findData(ad))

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
            QMessageBox.warning(self, "İşlem kaydedilemedi", str(hata))
            return

        self.accept()

    def silme_onayi_al(self):
        if silme_onaylandi_mi(self):
            self.done(self.SILME_ONAYLANDI)


def islem_formunu_hazirla(ebeveyn=None, kategoriler=None):
    return IslemFormu(ebeveyn, kategoriler)
