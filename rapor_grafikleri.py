from decimal import Decimal
from math import ceil

from PyQt5.QtCore import QLocale, QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import QWidget


GELIR_RENGI = "#267567"
GIDER_RENGI = "#AC543C"
PASTA_RENKLERI = (
    "#794F71", "#338277", "#BA755C", "#6276A4",
    "#B76A91", "#787D48", "#8A6654", "#567F94",
)


def dilim_rengi(sira):
    return QColor(PASTA_RENKLERI[sira % len(PASTA_RENKLERI)])


class AylikGelirGiderGrafigi(QWidget):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.ilk_ay = None
        self.ay_sayisi = 0
        self.ayliklar = {}
        self.turkce = QLocale(QLocale.Turkish, QLocale.Turkey)
        self.setAccessibleName("Aylık gelir ve gider karşılaştırması")

    def verileri_guncelle(self, ilk_ay, ay_sayisi, ayliklar):
        self.ilk_ay = ilk_ay
        self.ay_sayisi = ay_sayisi
        self.ayliklar = ayliklar
        self.update()

    def paintEvent(self, olay):
        cizici = QPainter(self)
        cizici.setRenderHint(QPainter.Antialiasing)
        cizici.setFont(QFont("Segoe UI", 9))
        en_yuksek = max((max(gelir, gider) for gelir, gider in self.ayliklar.values()), default=0)
        if not en_yuksek:
            cizici.setPen(QColor("#6C5264"))
            cizici.drawText(self.rect(), Qt.AlignCenter, "Bu tarih aralığında işlem yok.")
            return

        cizici.setPen(QColor("#624B5C"))
        for x, renk, metin in ((4, GELIR_RENGI, "Gelir"), (70, GIDER_RENGI, "Gider")):
            cizici.fillRect(QRectF(x, 7, 10, 10), QColor(renk))
            cizici.drawText(QRectF(x + 15, 0, 46, 24), Qt.AlignVCenter, metin)
        cizici.drawText(QRectF(self.width() - 25, 0, 25, 24), Qt.AlignRight | Qt.AlignVCenter, "TL")

        alan = QRectF(64, 34, max(1, self.width() - 77), max(1, self.height() - 64))
        bolum = Decimal(en_yuksek) / 4
        birim = Decimal(1).scaleb(bolum.adjusted())
        tik_araligi = next(birim * kat for kat in (1, 2, Decimal("2.5"), 5, 10) if birim * kat >= bolum)
        tepe = tik_araligi * 4
        for adim in range(5):
            y = alan.bottom() - alan.height() * adim / 4
            cizici.setPen(QPen(QColor("#EDE4EA"), 1))
            cizici.drawLine(QPointF(alan.left(), y), QPointF(alan.right(), y))
            tutar = tik_araligi * adim
            metin = f"{tutar:,.2f}" if tik_araligi < 1 else f"{tutar:,.0f}"
            metin = metin.translate(str.maketrans(".,", ",."))
            metin = cizici.fontMetrics().elidedText(metin, Qt.ElideLeft, 59)
            cizici.setPen(QColor("#624B5C"))
            cizici.drawText(QRectF(0, y - 9, 58, 18), Qt.AlignRight | Qt.AlignVCenter, metin)

        ay_genisligi = alan.width() / self.ay_sayisi
        sutun_genisligi = min(36, ay_genisligi * 0.31)
        ara = min(6, ay_genisligi * 0.09)
        for ay_indeksi, (gelir, gider) in self.ayliklar.items():
            merkez = alan.left() + (ay_indeksi + 0.5) * ay_genisligi
            for x, tutar, renk in (
                (merkez - ara / 2 - sutun_genisligi, gelir, GELIR_RENGI),
                (merkez + ara / 2, gider, GIDER_RENGI),
            ):
                if tutar:
                    yukseklik = float(tutar / tepe) * alan.height()
                    cizici.setPen(Qt.NoPen)
                    cizici.setBrush(QColor(renk))
                    cizici.drawRoundedRect(
                        QRectF(x, alan.bottom() - yukseklik, sutun_genisligi, yukseklik), 2, 2
                    )

        cizici.setPen(QColor("#624B5C"))
        etiket_araligi = max(1, ceil(60 / ay_genisligi))
        etiket_genisligi = min(90, ay_genisligi * etiket_araligi)
        ayni_yil = self.ilk_ay.year() == self.ilk_ay.addMonths(self.ay_sayisi - 1).year()
        for ay_indeksi in range(0, self.ay_sayisi, etiket_araligi):
            ay = self.ilk_ay.addMonths(ay_indeksi)
            bicim = "MMMM" if ayni_yil and etiket_genisligi >= 80 else "MMM yy"
            metin = self.turkce.toString(ay, bicim)
            merkez = alan.left() + (ay_indeksi + 0.5) * ay_genisligi
            cizici.drawText(
                QRectF(merkez - etiket_genisligi / 2, alan.bottom() + 6, etiket_genisligi, 22),
                Qt.AlignHCenter | Qt.AlignVCenter,
                metin,
            )


class KategoriGiderGrafigi(QWidget):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.tutarlar = []
        self.setAccessibleName("Kategoriye göre gider dağılımı")

    def verileri_guncelle(self, giderler):
        self.tutarlar = [tutar for _, tutar in giderler]
        self.update()

    def paintEvent(self, olay):
        cizici = QPainter(self)
        cizici.setRenderHint(QPainter.Antialiasing)
        cizici.setFont(QFont("Segoe UI", 9))
        toplam = sum(self.tutarlar)
        if not toplam:
            cizici.setPen(QColor("#6C5264"))
            cizici.drawText(self.rect(), Qt.AlignCenter, "Gider kaydı yok.")
            return

        cap = max(1, min(self.width() - 16, self.height() - 16, 218))
        alan = QRectF((self.width() - cap) / 2, (self.height() - cap) / 2, cap, cap)
        aci = 90 * 16
        birikim = 0
        cizici.setPen(QPen(QColor("#FFFFFF"), 1))
        for sira, tutar in enumerate(self.tutarlar):
            sonraki_aci = 90 * 16 - round((birikim + tutar) / toplam * 360 * 16)
            cizici.setBrush(dilim_rengi(sira))
            cizici.drawPie(alan, aci, sonraki_aci - aci)
            aci = sonraki_aci
            birikim += tutar
