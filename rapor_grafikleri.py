from decimal import Decimal
from html import escape
from math import ceil, cos, radians, sin

from PyQt5.QtCore import QEvent, QLocale, QPointF, QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QToolTip, QWidget

from arayuz_stili import etkin_tema, tema_rengi


GELIR_RENGI = "#267567"
GIDER_RENGI = "#AC543C"
PASTA_RENKLERI = (
    "#794F71", "#338277", "#BA755C", "#6276A4",
    "#B76A91", "#787D48", "#8A6654", "#567F94",
)


def dilim_rengi(sira):
    return QColor(PASTA_RENKLERI[sira % len(PASTA_RENKLERI)])


def gider_payi_yazisi(tutar, toplam):
    return f"%{tutar / toplam * 100:.1f}".replace(".", ",")


def sutun_sekli(alan):
    yaricap = min(7, alan.width() / 3, alan.height() / 2)
    sol, ust, sag, alt = alan.left(), alan.top(), alan.right(), alan.bottom()
    sekil = QPainterPath(QPointF(sol, alt))
    sekil.lineTo(sol, ust + yaricap)
    sekil.quadTo(sol, ust, sol + yaricap, ust)
    sekil.lineTo(sag - yaricap, ust)
    sekil.quadTo(sag, ust, sag, ust + yaricap)
    sekil.lineTo(sag, alt)
    sekil.closeSubpath()
    return sekil


def dilim_yazi_rengi(renk):
    kanallar = (renk.redF(), renk.greenF(), renk.blueF())
    dogrusal = [deger / 12.92 if deger <= 0.04045 else ((deger + 0.055) / 1.055) ** 2.4 for deger in kanallar]
    parlaklik = sum(deger * agirlik for deger, agirlik in zip(dogrusal, (0.2126, 0.7152, 0.0722)))
    return QColor("#171420" if parlaklik > 0.18 else "#FFFFFF")


class AylikGelirGiderGrafigi(QWidget):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.ilk_ay = None
        self.ay_sayisi = 0
        self.ayliklar = {}
        self.hafta_etiketleri = ()
        self.turkce = QLocale(QLocale.Turkish, QLocale.Turkey)
        self.setAccessibleName("Aylık gelir ve gider karşılaştırması")

    def verileri_guncelle(self, ilk_ay, ay_sayisi, ayliklar):
        self.ilk_ay = ilk_ay
        self.ay_sayisi = ay_sayisi
        self.ayliklar = ayliklar
        self.hafta_etiketleri = ()
        self.update()

    def haftalik_verileri_guncelle(self, ayin_gun_sayisi, haftaliklar):
        self.hafta_etiketleri = tuple(
            f"{gun}–{min(gun + 6, ayin_gun_sayisi)}" if gun < ayin_gun_sayisi else str(gun)
            for gun in range(1, ayin_gun_sayisi + 1, 7)
        )
        self.ay_sayisi = len(self.hafta_etiketleri)
        self.ayliklar = haftaliklar
        self.update()

    def paintEvent(self, olay):
        cizici = QPainter(self)
        cizici.setRenderHint(QPainter.Antialiasing)
        yazi = QFont("Segoe UI")
        yazi.setPixelSize(14 if self.width() >= 850 else 12)
        cizici.setFont(yazi)
        metin_rengi = QColor(tema_rengi("#624B5C"))
        koyu = etkin_tema() == "koyu"
        gelir_rengi = QColor(GELIR_RENGI).lighter(138) if koyu else QColor(GELIR_RENGI)
        gider_rengi = QColor(GIDER_RENGI).lighter(136) if koyu else QColor(GIDER_RENGI)
        en_yuksek = max((max(gelir, gider) for gelir, gider in self.ayliklar.values()), default=0)
        if not en_yuksek:
            cizici.setPen(metin_rengi)
            cizici.drawText(self.rect(), Qt.AlignCenter, "Bu tarih aralığında işlem yok.")
            return

        for x, renk, metin in ((4, gelir_rengi, "Gelir"), (70, gider_rengi, "Gider")):
            cizici.setPen(Qt.NoPen)
            cizici.setBrush(renk)
            cizici.drawRoundedRect(QRectF(x, 7, 11, 10), 3, 3)
            cizici.setPen(metin_rengi)
            cizici.drawText(QRectF(x + 15, 0, 46, 24), Qt.AlignVCenter, metin)
        cizici.drawText(QRectF(self.width() - 25, 0, 25, 24), Qt.AlignRight | Qt.AlignVCenter, "TL")

        alan = QRectF(64, 34, max(1, self.width() - 77), max(1, self.height() - 64))
        bolum = Decimal(en_yuksek) / 4
        birim = Decimal(1).scaleb(bolum.adjusted())
        tik_araligi = next(birim * kat for kat in (1, 2, Decimal("2.5"), 5, 10) if birim * kat >= bolum)
        tepe = tik_araligi * 4
        for adim in range(5):
            y = alan.bottom() - alan.height() * adim / 4
            cizici.setPen(QPen(QColor(tema_rengi("#EDE4EA", "border")), 1))
            cizici.drawLine(QPointF(alan.left(), y), QPointF(alan.right(), y))
            tutar = tik_araligi * adim
            metin = f"{tutar:,.2f}" if tik_araligi < 1 else f"{tutar:,.0f}"
            metin = metin.translate(str.maketrans(".,", ",."))
            metin = cizici.fontMetrics().elidedText(metin, Qt.ElideLeft, 59)
            cizici.setPen(metin_rengi)
            cizici.drawText(QRectF(0, y - 9, 58, 18), Qt.AlignRight | Qt.AlignVCenter, metin)

        ay_genisligi = alan.width() / self.ay_sayisi
        sutun_genisligi = min(52, ay_genisligi * 0.31)
        ara = min(8, ay_genisligi * 0.10)
        for ay_indeksi, (gelir, gider) in self.ayliklar.items():
            merkez = alan.left() + (ay_indeksi + 0.5) * ay_genisligi
            for x, tutar, renk in (
                (merkez - ara / 2 - sutun_genisligi, gelir, gelir_rengi),
                (merkez + ara / 2, gider, gider_rengi),
            ):
                if tutar:
                    yukseklik = float(tutar / tepe) * alan.height()
                    sutun = QRectF(x, alan.bottom() - yukseklik, sutun_genisligi, yukseklik)
                    gecis = QLinearGradient(sutun.topLeft(), sutun.bottomLeft())
                    gecis.setColorAt(0, renk.lighter(126))
                    gecis.setColorAt(1, renk)
                    cizici.fillPath(sutun_sekli(sutun), QBrush(gecis))

        cizici.setPen(metin_rengi)
        etiket_araligi = max(1, ceil(60 / ay_genisligi))
        etiket_genisligi = min(90, ay_genisligi * etiket_araligi)
        for ay_indeksi in range(0, self.ay_sayisi, etiket_araligi):
            if self.hafta_etiketleri:
                metin = self.hafta_etiketleri[ay_indeksi]
            else:
                ay = self.ilk_ay.addMonths(ay_indeksi)
                son_ay = self.ilk_ay.addMonths(self.ay_sayisi - 1)
                bicim = "MMMM" if self.ilk_ay.year() == son_ay.year() and etiket_genisligi >= 80 else "MMM yy"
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
        self.giderler = []
        self.dilimler = []
        self.setAccessibleName("Kategoriye göre gider dağılımı")

    def verileri_guncelle(self, giderler):
        self.giderler = giderler
        self.dilimler = []
        self.update()

    def event(self, olay):
        if olay.type() == QEvent.ToolTip:
            konum = QPointF(olay.pos())
            for sekil, ipucu in self.dilimler:
                if sekil.contains(konum):
                    QToolTip.showText(olay.globalPos(), ipucu, self)
                    return True
            QToolTip.hideText()
            return True
        return super().event(olay)

    def paintEvent(self, olay):
        cizici = QPainter(self)
        cizici.setRenderHint(QPainter.Antialiasing)
        toplam = sum(tutar for _, tutar in self.giderler)
        if not toplam:
            cizici.setPen(QColor(tema_rengi("#6C5264")))
            cizici.drawText(self.rect(), Qt.AlignCenter, "Gider kaydı yok.")
            return

        cap = max(1, min(self.width() - 16, self.height() - 16, 264))
        alan = QRectF((self.width() - cap) / 2, (self.height() - cap) / 2, cap, cap)
        cizgi = QPen(QColor(tema_rengi("#FFFFFF", "background")), 2)
        yazi = QFont("Segoe UI")
        yazi.setBold(True)
        yazi.setPixelSize(14 if cap >= 225 else 12)
        cizici.setFont(yazi)
        self.dilimler = []
        aci = 90.0
        birikim = 0
        etiketler = []
        for sira, (kategori, tutar) in enumerate(self.giderler):
            sonraki_aci = 90 - float((birikim + tutar) / toplam) * 360
            sekil = QPainterPath()
            if len(self.giderler) == 1:
                sekil.addEllipse(alan)
            else:
                sekil.moveTo(alan.center())
                sekil.arcTo(alan, aci, sonraki_aci - aci)
                sekil.closeSubpath()
            renk = dilim_rengi(sira)
            cizici.fillPath(sekil, renk)
            cizici.strokePath(sekil, cizgi)
            metin = gider_payi_yazisi(tutar, toplam)
            self.dilimler.append((sekil, f"<span>{escape(kategori)} · {metin}</span>"))
            etiketler.append((sekil, renk, (aci + sonraki_aci) / 2, metin))
            aci = sonraki_aci
            birikim += tutar

        for sekil, renk, aci, metin in etiketler:
            kutu = self.etiket_konumu(cizici, alan, sekil, aci, metin)
            if kutu is not None:
                cizici.setPen(dilim_yazi_rengi(renk))
                cizici.drawText(kutu, Qt.AlignCenter, metin)

    def etiket_konumu(self, cizici, alan, sekil, aci, metin):
        metrik = cizici.fontMetrics()
        genislik = metrik.horizontalAdvance(metin) + 6
        yukseklik = metrik.height() + 4
        yon = radians(aci)
        oranlar = (0,) if len(self.giderler) == 1 else (0.59, 0.70, 0.81, 0.90)
        for oran in oranlar:
            uzaklik = alan.width() / 2 * oran
            x = alan.center().x() + cos(yon) * uzaklik
            y = alan.center().y() - sin(yon) * uzaklik
            kutu = QRectF(x - genislik / 2, y - yukseklik / 2, genislik, yukseklik)
            if sekil.contains(kutu):
                return kutu
        return None
