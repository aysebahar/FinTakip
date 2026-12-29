from decimal import Decimal

from PyQt5.QtCore import QDate, QLocale
from PyQt5.QtWidgets import QDialog, QInputDialog

from arayuz_stili import sorgu_formunu_temale
from islemler import aylik_ozet, para_yazisi


class AylikHarcamaLimiti:
    def __init__(self, pencere, islemler, limitler, finans_kaydet):
        self.pencere = pencere
        self.islemler = islemler
        self.limitler = limitler
        self.finans_kaydet = finans_kaydet
        pencere.btnAylikLimitDuzenle.clicked.connect(self.duzenle)

    def limit_anahtari(self, tarih):
        return tarih.toString("yyyy-MM")

    def limiti_oku(self, tarih):
        return Decimal(self.limitler.get(self.limit_anahtari(tarih), 0)) / 100

    def yenile(self):
        bugun = QDate.currentDate()
        _, gider, _ = aylik_ozet(self.islemler, bugun)
        limit = self.limiti_oku(bugun)
        pencere = self.pencere
        cubuk = pencere.prgAylikHarcama
        pencere.lblLimitHarcanan.setText(f"{para_yazisi(gider)} harcandı")
        pencere.lblLimitKalan.setVisible(bool(limit))
        cubuk.setVisible(bool(limit))
        if not limit:
            pencere.btnAylikLimitDuzenle.setText("Limit belirle")
            pencere.lblLimitToplam.setText("Bu ay için genel limit belirlenmedi.")
            return

        kalan = limit - gider
        pencere.btnAylikLimitDuzenle.setText("Düzenle")
        pencere.lblLimitToplam.setText(f"Limit {para_yazisi(limit)}")
        durum = "kaldı" if kalan >= 0 else "aşıldı"
        pencere.lblLimitKalan.setText(f"{para_yazisi(abs(kalan))} {durum}")
        yuzde = round(gider / limit * 100)
        cubuk.setValue(min(yuzde, 100))
        cubuk.setToolTip(f"Aylık limitin %{yuzde} kadarı kullanıldı.")
        cubuk.setProperty("limitDurumu", "asildi" if kalan < 0 else "yakin" if gider >= limit * Decimal("0.8") else "normal")
        cubuk.style().unpolish(cubuk)
        cubuk.style().polish(cubuk)

    def duzenle(self):
        tarih = QDate.currentDate()
        turkce = QLocale(QLocale.Turkish, QLocale.Turkey)
        form = QInputDialog(self.pencere)
        form.setLocale(turkce)
        form.setWindowTitle("Aylık harcama limiti")
        form.setLabelText(f"{turkce.toString(tarih, 'MMMM yyyy')} için toplam gider limiti (TL)\n0 girerek limiti kaldırabilirsin.")
        form.setInputMode(QInputDialog.DoubleInput)
        form.setDoubleRange(0, 999_999_999.99)
        form.setDoubleDecimals(2)
        form.setDoubleValue(float(self.limiti_oku(tarih)))
        form.setOkButtonText("Kaydet")
        form.setCancelButtonText("Vazgeç")
        form.setMinimumWidth(410)
        sorgu_formunu_temale(form)
        if form.exec_() != QDialog.Accepted:
            return

        kurus = int(Decimal(str(form.doubleValue())) * 100)
        anahtar = self.limit_anahtari(tarih)
        if kurus:
            self.limitler[anahtar] = kurus
        else:
            self.limitler.pop(anahtar, None)
        if self.finans_kaydet():
            self.yenile()
