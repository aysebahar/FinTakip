from pathlib import Path
from unicodedata import combining, normalize

from PyQt5 import uic
from PyQt5.QtWidgets import QDialog

from arayuz_stili import temayi_uygula


VARSAYILAN_KATEGORILER = {
    "Maaş": "gelir",
    "Burs": "gelir",
    "Market": "gider",
    "Ulaşım": "gider",
    "Yurt": "gider",
    "Kira": "gider",
    "Yemek": "gider",
}


def arama_metni(metin):
    metin = normalize("NFKD", metin.casefold().replace("ı", "i"))
    return "".join(harf for harf in metin if not combining(harf))


def kategorileri_hazirla(islemler=()):
    kategoriler = {ad: {tur} for ad, tur in VARSAYILAN_KATEGORILER.items()}
    for islem in islemler:
        kategori, tur = islem[2:4]
        kategoriler.setdefault(kategori, set()).add(tur)
    return kategoriler


def kategori_adlari(kategoriler, tur=None):
    return [ad for ad, turler in kategoriler.items() if tur is None or tur in turler]


def kategori_ekle(ebeveyn, kategoriler, tur=None, ad=None):
    if tur is None or ad is None:
        form = uic.loadUi(str(Path(__file__).with_name("kategori_formu.ui")), QDialog(ebeveyn))
        temayi_uygula(form)
        if tur is not None:
            form.cmbKategoriFormTuru.setCurrentText(tur.capitalize())
            form.cmbKategoriFormTuru.setEnabled(False)
        if ad is not None:
            form.txtKategoriFormAdi.setText(ad)
            form.txtKategoriFormAdi.setReadOnly(True)

        def kaydet():
            if not form.txtKategoriFormAdi.text().strip():
                form.lblKategoriFormHata.setText("Bir kategori adı yaz.")
                form.lblKategoriFormHata.show()
                form.txtKategoriFormAdi.setFocus()
                return
            form.accept()

        form.lblKategoriFormHata.hide()
        form.btnKategoriFormKaydet.clicked.connect(kaydet)
        form.btnKategoriFormVazgec.clicked.connect(form.reject)
        form.txtKategoriFormAdi.textChanged.connect(form.lblKategoriFormHata.hide)
        form.txtKategoriFormAdi.setFocus()
        if form.exec_() != QDialog.Accepted:
            return None
        ad = form.txtKategoriFormAdi.text()
        tur = form.cmbKategoriFormTuru.currentText().lower()

    ad = ad.strip()
    if not ad:
        return None

    aranan = arama_metni(ad)
    ad = next((mevcut for mevcut in kategoriler if arama_metni(mevcut) == aranan), ad)
    kategoriler.setdefault(ad, set()).add(tur)
    return ad
