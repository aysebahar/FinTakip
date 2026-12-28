from html import escape
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QDate, QLocale, QPointF, Qt
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QTextCharFormat
from PyQt5.QtWidgets import (
    QCalendarWidget,
    QDialog,
    QLabel,
    QListWidgetItem,
    QMenu,
    QMessageBox,
)


RENKLER = {
    "Gül kurusu": ("#A63248", "#FAEFF4"),
    "Mor": ("#70458C", "#F2ECF7"),
    "Mavi": ("#286387", "#EAF3FA"),
    "Yeşil": ("#356850", "#EAF4EE"),
    "Turuncu": ("#944D28", "#FBF0E6"),
}
VARSAYILAN_RENK = "Gül kurusu"
TURKCE = QLocale(QLocale.Turkish, QLocale.Turkey)


def renk_simgesi(renk):
    simge = QPixmap(12, 12)
    simge.fill(QColor(RENKLER[renk][0]))
    return QIcon(simge)


def arti_simgesi():
    simge = QPixmap(28, 28)
    simge.setDevicePixelRatio(2)
    simge.fill(Qt.transparent)
    cizim = QPainter(simge)
    cizim.setRenderHint(QPainter.Antialiasing)
    kalem = QPen(QColor("#50354B"), 1.6)
    kalem.setCapStyle(Qt.RoundCap)
    cizim.setPen(kalem)
    cizim.drawLine(3, 7, 11, 7)
    cizim.drawLine(7, 3, 7, 11)
    cizim.end()
    return QIcon(simge)


class HatirlaticiTakvimi(QCalendarWidget):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.gun_renkleri = {}

    def paintCell(self, cizim, alan, tarih):
        super().paintCell(cizim, alan, tarih)
        renkler = self.gun_renkleri.get(tarih, ())
        if not renkler:
            return

        cizim.save()
        cizim.setRenderHint(QPainter.Antialiasing)
        cizim.setPen(Qt.NoPen)
        x = alan.center().x() - (len(renkler) - 1) * 3
        for renk in renkler:
            cizim.setBrush(QColor(RENKLER[renk][0]))
            cizim.drawEllipse(QPointF(x, alan.bottom() - 3), 2, 2)
            x += 6
        cizim.restore()


class HatirlaticiFormu(QDialog):
    SILME_ONAYLANDI = 2

    def __init__(self, pencere, kayitlar=None):
        super().__init__(pencere)
        uic.loadUi(str(Path(__file__).with_name("hatirlatici_formu.ui")), self)
        self.kayitlar = kayitlar
        self.kayit_indeksi = None
        self.yeni_kayit = None

        for renk in RENKLER:
            self.cmbHatirlaticiRengi.addItem(renk_simgesi(renk), renk)
        self.cmbHatirlaticiRengi.setCurrentText(VARSAYILAN_RENK)
        self.dtHatirlaticiTarihi.setDate(QDate.currentDate())

        self.btnHatirlaticiKaydet.clicked.connect(self.kaydet)
        self.btnHatirlaticiVazgec.clicked.connect(self.formdan_cik)
        self.btnHatirlaticiListeKapat.clicked.connect(self.reject)
        self.btnSeciliHatirlaticiyiDuzenle.clicked.connect(self.seciliyi_duzenle)
        self.btnSeciliHatirlaticiyiSil.clicked.connect(self.seciliyi_sil)
        self.lstHatirlaticilar.itemActivated.connect(self.seciliyi_duzenle)

        if kayitlar is None:
            self.stkHatirlatici.setCurrentWidget(self.sayfaHatirlaticiForm)
            self.setWindowTitle("Yeni Hatırlatıcı")
            self.lblHatirlaticiFormBasligi.setText("Yeni Hatırlatıcı")
            self.btnHatirlaticiKaydet.setDefault(True)
            self.txtHatirlaticiAdi.setFocus()
        else:
            for indeks, (baslik, tarih, renk) in sorted(
                enumerate(kayitlar), key=lambda oge: oge[1][1]
            ):
                tarih_yazisi = TURKCE.toString(tarih, "d MMMM yyyy")
                satir = QListWidgetItem(renk_simgesi(renk), f"{baslik}\n{tarih_yazisi} · {renk}")
                satir.setData(Qt.UserRole, indeks)
                self.lstHatirlaticilar.addItem(satir)
            self.lstHatirlaticilar.setCurrentRow(0)
            self.listeyi_goster()

    def listeyi_goster(self):
        self.setWindowTitle("Hatırlatıcı düzenle")
        self.lblHatirlaticiFormBasligi.setText("Hatırlatıcı düzenle")
        self.stkHatirlatici.setCurrentWidget(self.sayfaHatirlaticiListe)
        self.btnSeciliHatirlaticiyiDuzenle.setDefault(True)
        self.lstHatirlaticilar.setFocus()

    def seciliyi_duzenle(self):
        satir = self.lstHatirlaticilar.currentItem()
        if satir is None:
            return

        self.kayit_indeksi = satir.data(Qt.UserRole)
        baslik, tarih, renk = self.kayitlar[self.kayit_indeksi]
        self.txtHatirlaticiAdi.setText(baslik)
        self.dtHatirlaticiTarihi.setDate(tarih)
        self.cmbHatirlaticiRengi.setCurrentText(renk)
        self.btnHatirlaticiVazgec.setText("Geri")
        self.stkHatirlatici.setCurrentWidget(self.sayfaHatirlaticiForm)
        self.btnHatirlaticiKaydet.setDefault(True)
        self.txtHatirlaticiAdi.setFocus()

    def seciliyi_sil(self):
        satir = self.lstHatirlaticilar.currentItem()
        if satir is None:
            return

        cevap = QMessageBox.question(
            self, "Hatırlatıcıyı Sil", "Seçili hatırlatıcı silinsin mi?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if cevap == QMessageBox.Yes:
            self.kayit_indeksi = satir.data(Qt.UserRole)
            self.done(self.SILME_ONAYLANDI)

    def formdan_cik(self):
        if self.kayitlar is None:
            self.reject()
        else:
            self.listeyi_goster()

    def kaydet(self):
        baslik = self.txtHatirlaticiAdi.text().strip()
        if not baslik:
            QMessageBox.warning(self, "Hatırlatıcı adı", "Bir hatırlatıcı adı yaz.")
            self.txtHatirlaticiAdi.setFocus()
            return

        self.yeni_kayit = (
            baslik,
            self.dtHatirlaticiTarihi.date(),
            self.cmbHatirlaticiRengi.currentText(),
        )
        self.accept()


class Hatirlaticilar:
    def __init__(self, pencere):
        self.pencere = pencere
        self.takvim = pencere.calPanelTakvimi
        self.kart_duzeni = pencere.lytHatirlaticiKartlari
        self.kayitlar = []

        menu = QMenu(pencere.btnHatirlaticiMenu)
        menu.addAction("Hatırlatıcı ekle", self.ekle)
        self.duzenle_eylemi = menu.addAction("Hatırlatıcıları düzenle", self.duzenle)
        self.duzenle_eylemi.setEnabled(False)
        pencere.btnHatirlaticiMenu.setIcon(arti_simgesi())
        pencere.btnHatirlaticiMenu.setMenu(menu)

    def ekle(self):
        form = HatirlaticiFormu(self.pencere)
        if form.exec_() == QDialog.Accepted:
            self.kayitlar.append(form.yeni_kayit)
            self.yenile()

    def duzenle(self):
        form = HatirlaticiFormu(self.pencere, self.kayitlar)
        sonuc = form.exec_()
        if sonuc == QDialog.Accepted:
            self.kayitlar[form.kayit_indeksi] = form.yeni_kayit
        elif sonuc == HatirlaticiFormu.SILME_ONAYLANDI:
            self.kayitlar.pop(form.kayit_indeksi)
        else:
            return

        self.yenile()

    def yenile(self):
        gun_renkleri = {}
        for _, tarih, renk in self.kayitlar:
            renkler = gun_renkleri.setdefault(tarih, [])
            if renk not in renkler:
                renkler.append(renk)

        for tarih in self.takvim.gun_renkleri.keys() - gun_renkleri.keys():
            self.takvim.setDateTextFormat(tarih, QTextCharFormat())
        self.takvim.gun_renkleri = gun_renkleri
        for tarih, renkler in gun_renkleri.items():
            vurgu, arka_plan = RENKLER[renkler[0]]
            isaret = QTextCharFormat()
            isaret.setForeground(QColor(vurgu))
            isaret.setBackground(QColor(arka_plan))
            isaret.setFontWeight(QFont.Bold)
            self.takvim.setDateTextFormat(tarih, isaret)
        self.takvim.updateCells()

        while self.kart_duzeni.count():
            kart = self.kart_duzeni.takeAt(0).widget()
            kart.hide()
            kart.deleteLater()

        for baslik, tarih, renk in sorted(self.kayitlar, key=lambda kayit: kayit[1]):
            tarih_yazisi = TURKCE.toString(tarih, "d MMMM yyyy")
            kart = QLabel(
                '<a href="takvim" style="text-decoration: none; color: #382B36;">'
                f'<b>{escape(baslik)}</b><br>'
                f'<span style="color: #6C5264; font-size: 12px;">{tarih_yazisi}</span>'
                '</a>'
            )
            kart.setProperty("hatirlaticiKart", True)
            vurgu, arka_plan = RENKLER[renk]
            kart.setStyleSheet(
                f'QLabel {{ background-color: {arka_plan}; border-left: 3px solid {vurgu}; }}'
            )
            kart.setWordWrap(True)
            kart.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
            kart.linkActivated.connect(lambda _baglanti, gun=tarih: self.takvim.setSelectedDate(gun))
            self.kart_duzeni.addWidget(kart)

        self.pencere.lblBildirimDurumu.setVisible(not self.kayitlar)
        self.duzenle_eylemi.setEnabled(bool(self.kayitlar))
