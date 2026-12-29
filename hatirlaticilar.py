from html import escape
from pathlib import Path
import re
from typing import NamedTuple, Optional

from PyQt5 import uic
from PyQt5.QtCore import QDate, QLocale, QObject, QPointF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPixmap, QTextCharFormat
from PyQt5.QtWidgets import (
    QCalendarWidget,
    QDialog,
    QFrame,
    QLabel,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from arayuz_stili import etkin_tema, mesaj_goster, onay_sor, tema_rengi, temayi_uygula
from kategoriler import arama_metni, kategori_adlari, kategorileri_hazirla


RENKLER = {
    "Gül kurusu": ("#A63248", "#FAEFF4"),
    "Mor": ("#70458C", "#F2ECF7"),
    "Mavi": ("#286387", "#EAF3FA"),
    "Yeşil": ("#356850", "#EAF4EE"),
    "Turuncu": ("#944D28", "#FBF0E6"),
}
VARSAYILAN_RENK = "Gül kurusu"
TURKCE = QLocale(QLocale.Turkish, QLocale.Turkey)


class HatirlaticiKaydi(NamedTuple):
    baslik: str
    tarih: QDate
    renk: str
    kategori: Optional[str] = None
    odendi: bool = False


def odeme_kategorisi(kayit, kategoriler):
    gider_kategorileri = kategori_adlari(kategoriler, "gider")
    if kayit.kategori in gider_kategorileri:
        return kayit.kategori
    baslik = " " + " ".join(re.findall(r"\w+", arama_metni(kayit.baslik))) + " "
    for kategori in sorted(gider_kategorileri, key=len, reverse=True):
        kelimeler = " ".join(re.findall(r"\w+", arama_metni(kategori)))
        if kelimeler and f" {kelimeler} " in baslik:
            return kategori
    return None


def renk_simgesi(renk):
    simge = QPixmap(12, 12)
    simge.fill(QColor(hatirlatici_renkleri(renk)[0]))
    return QIcon(simge)


def hatirlatici_renkleri(renk):
    vurgu, zemin = RENKLER[renk]
    if etkin_tema() != "koyu":
        return vurgu, zemin
    koyu_zemin = QColor(tema_rengi("#FFFFFF", "background"))
    ana_renk = QColor(vurgu)
    karisim = QColor.fromRgbF(
        koyu_zemin.redF() * 0.78 + ana_renk.redF() * 0.22,
        koyu_zemin.greenF() * 0.78 + ana_renk.greenF() * 0.22,
        koyu_zemin.blueF() * 0.78 + ana_renk.blueF() * 0.22,
    )
    return ana_renk.lighter(169).name(), karisim.name()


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
            cizim.setBrush(QColor(hatirlatici_renkleri(renk)[0]))
            cizim.drawEllipse(QPointF(x, alan.bottom() - 3), 2, 2)
            x += 6
        cizim.restore()


class HatirlaticiFormu(QDialog):
    SILME_ONAYLANDI = 2
    ODEME_ISTENDI = 3

    def __init__(self, pencere, kayitlar=None, kategoriler=None):
        super().__init__(pencere)
        uic.loadUi(str(Path(__file__).with_name("hatirlatici_formu.ui")), self)
        temayi_uygula(self)
        self.kayitlar = None if kayitlar is None else [HatirlaticiKaydi(*kayit) for kayit in kayitlar]
        self.kayit_indeksi = None
        self.yeni_kayit = None

        for renk in RENKLER:
            self.cmbHatirlaticiRengi.addItem(renk_simgesi(renk), renk)
        self.cmbHatirlaticiRengi.setCurrentText(VARSAYILAN_RENK)
        self.dtHatirlaticiTarihi.setDate(QDate.currentDate())
        self.cmbHatirlaticiGiderKategorisi.addItem("Otomatik seç")
        for ad in kategori_adlari(kategoriler or {}, "gider"):
            self.cmbHatirlaticiGiderKategorisi.addItem(ad, ad)

        self.btnHatirlaticiKaydet.clicked.connect(self.kaydet)
        self.btnHatirlaticiVazgec.clicked.connect(self.formdan_cik)
        self.btnSeciliHatirlaticiyiDuzenle.clicked.connect(self.seciliyi_duzenle)
        self.btnSeciliHatirlaticiyiSil.clicked.connect(self.seciliyi_sil)
        self.btnSeciliHatirlaticiOdendi.clicked.connect(self.secili_odemeyi_ac)
        self.lstHatirlaticilar.currentRowChanged.connect(self.odeme_dugmesini_guncelle)
        self.lstHatirlaticilar.itemActivated.connect(self.seciliyi_duzenle)

        if kayitlar is None:
            self.txtHatirlaticiAdi.setFocus()
        else:
            for indeks, kayit in sorted(
                enumerate(self.kayitlar), key=lambda oge: oge[1].tarih
            ):
                tarih_yazisi = TURKCE.toString(kayit.tarih, "d MMMM yyyy")
                durum = " · Ödendi" if kayit.odendi else ""
                satir = QListWidgetItem(
                    renk_simgesi(kayit.renk), f"{kayit.baslik}\n{tarih_yazisi} · {kayit.renk}{durum}",
                )
                satir.setData(Qt.UserRole, indeks)
                self.lstHatirlaticilar.addItem(satir)
            self.lstHatirlaticilar.setCurrentRow(0)
            self.listeyi_goster()
        self.odeme_dugmesini_guncelle()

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
        kayit = self.kayitlar[self.kayit_indeksi]
        self.txtHatirlaticiAdi.setText(kayit.baslik)
        self.dtHatirlaticiTarihi.setDate(kayit.tarih)
        self.cmbHatirlaticiRengi.setCurrentText(kayit.renk)
        self.cmbHatirlaticiGiderKategorisi.setCurrentIndex(
            max(0, self.cmbHatirlaticiGiderKategorisi.findData(kayit.kategori))
        )
        self.cmbHatirlaticiGiderKategorisi.setEnabled(not kayit.odendi)
        self.btnHatirlaticiVazgec.setText("Geri")
        self.stkHatirlatici.setCurrentWidget(self.sayfaHatirlaticiForm)
        self.btnHatirlaticiKaydet.setDefault(True)
        self.txtHatirlaticiAdi.setFocus()

    def seciliyi_sil(self):
        satir = self.lstHatirlaticilar.currentItem()
        if satir is None:
            return

        if onay_sor(self, "Hatırlatıcıyı Sil", "Seçili hatırlatıcı silinsin mi?"):
            self.kayit_indeksi = satir.data(Qt.UserRole)
            self.done(self.SILME_ONAYLANDI)

    def formdan_cik(self):
        if self.kayitlar is None:
            self.reject()
        else:
            self.listeyi_goster()

    def odeme_dugmesini_guncelle(self):
        satir = self.lstHatirlaticilar.currentItem()
        self.btnSeciliHatirlaticiOdendi.setEnabled(
            satir is not None and not self.kayitlar[satir.data(Qt.UserRole)].odendi
        )

    def secili_odemeyi_ac(self):
        satir = self.lstHatirlaticilar.currentItem()
        if satir is None:
            return
        indeks = satir.data(Qt.UserRole)
        if not self.kayitlar[indeks].odendi:
            self.kayit_indeksi = indeks
            self.done(self.ODEME_ISTENDI)

    def kaydet(self):
        baslik = self.txtHatirlaticiAdi.text().strip()
        if not baslik:
            mesaj_goster(self, "Hatırlatıcı adı", "Bir hatırlatıcı adı yaz.", QMessageBox.Warning)
            self.txtHatirlaticiAdi.setFocus()
            return

        eski = self.kayitlar[self.kayit_indeksi] if self.kayit_indeksi is not None else None
        odendi = eski is not None and eski.odendi
        self.yeni_kayit = HatirlaticiKaydi(
            baslik,
            self.dtHatirlaticiTarihi.date(),
            self.cmbHatirlaticiRengi.currentText(),
            eski.kategori if odendi else self.cmbHatirlaticiGiderKategorisi.currentData(),
            odendi,
        )
        self.accept()


class Hatirlaticilar(QObject):
    odeme_istendi = pyqtSignal(int)

    def __init__(self, pencere, kategoriler=None, kayitlar=None, finans_kaydet=None):
        super().__init__(pencere)
        self.pencere = pencere
        self.kategoriler = kategorileri_hazirla() if kategoriler is None else kategoriler
        self.takvim = pencere.calPanelTakvimi
        self.kart_duzeni = pencere.lytHatirlaticiKartlari
        self.kayitlar = [] if kayitlar is None else kayitlar
        self.finans_kaydet = finans_kaydet
        self.gun_kartlari = {}
        self.takvim.clicked.connect(self.gunun_kartina_git)

        menu = QMenu(pencere.btnHatirlaticiMenu)
        menu.addAction("Hatırlatıcı ekle", self.ekle)
        self.duzenle_eylemi = menu.addAction("Hatırlatıcıları düzenle", self.duzenle)
        self.duzenle_eylemi.setEnabled(False)
        pencere.btnHatirlaticiMenu.setMenu(menu)

    def ekle(self):
        form = HatirlaticiFormu(self.pencere, kategoriler=self.kategoriler)
        if form.exec_() == QDialog.Accepted:
            self.kayitlar.append(form.yeni_kayit)
            if self.finans_kaydet is None or self.finans_kaydet():
                self.yenile()

    def duzenle(self):
        form = HatirlaticiFormu(self.pencere, self.kayitlar, self.kategoriler)
        sonuc = form.exec_()
        if sonuc == QDialog.Accepted:
            self.kayitlar[form.kayit_indeksi] = form.yeni_kayit
        elif sonuc == HatirlaticiFormu.SILME_ONAYLANDI:
            self.kayitlar.pop(form.kayit_indeksi)
        elif sonuc == HatirlaticiFormu.ODEME_ISTENDI:
            self.odeme_istendi.emit(form.kayit_indeksi)
            return
        else:
            return

        if self.finans_kaydet is None or self.finans_kaydet():
            self.yenile()

    def odemeyi_tamamla(self, indeks, kayit, kategori):
        if not 0 <= indeks < len(self.kayitlar) or self.kayitlar[indeks] is not kayit or kayit.odendi:
            return False
        self.kayitlar[indeks] = kayit._replace(kategori=kategori, odendi=True)
        return True

    def gunun_kartina_git(self, tarih):
        kart = self.gun_kartlari.get(tarih)
        if kart is not None:
            self.pencere.scrPanelIcerik.ensureWidgetVisible(kart, 12, 12)

    def yenile(self):
        self.kayitlar[:] = [
            kayit if isinstance(kayit, HatirlaticiKaydi) else HatirlaticiKaydi(*kayit)
            for kayit in self.kayitlar
        ]
        gun_renkleri = {}
        for kayit in self.kayitlar:
            renkler = gun_renkleri.setdefault(kayit.tarih, [])
            if kayit.renk not in renkler:
                renkler.append(kayit.renk)

        for tarih in self.takvim.gun_renkleri.keys() - gun_renkleri.keys():
            self.takvim.setDateTextFormat(tarih, QTextCharFormat())
        self.takvim.gun_renkleri = gun_renkleri
        for tarih, renkler in gun_renkleri.items():
            vurgu, arka_plan = hatirlatici_renkleri(renkler[0])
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

        self.gun_kartlari.clear()
        sirali_kayitlar = sorted(enumerate(self.kayitlar), key=lambda oge: (oge[1].tarih, oge[1].odendi))
        for indeks, kayit in sirali_kayitlar:
            kart = self.karti_olustur(indeks, kayit)
            self.kart_duzeni.addWidget(kart)
            self.gun_kartlari.setdefault(kayit.tarih, kart)

        self.pencere.lblBildirimDurumu.setVisible(not self.kayitlar)
        self.duzenle_eylemi.setEnabled(bool(self.kayitlar))

    def karti_olustur(self, indeks, kayit):
        kart = QFrame()
        kart.setObjectName("frmHatirlaticiKarti")
        vurgu, arka_plan = hatirlatici_renkleri(kayit.renk)
        kart.setStyleSheet(
            f"QFrame#frmHatirlaticiKarti {{ background-color: {arka_plan}; "
            f"border: 1px solid {tema_rengi('#EAD8E1', 'border')}; "
            f"border-left: 3px solid {vurgu}; border-radius: 8px; }}"
        )
        yerlesim = QVBoxLayout(kart)
        yerlesim.setContentsMargins(10, 7, 10, 8)
        yerlesim.setSpacing(5)
        tarih_yazisi = TURKCE.toString(kayit.tarih, "d MMMM yyyy")
        baslik_rengi = tema_rengi("#382B36")
        tarih_rengi = tema_rengi("#6C5264")
        metin = QLabel(
            f'<a href="takvim" style="text-decoration: none; color: {baslik_rengi};">'
            f'<b>{escape(kayit.baslik)}</b><br>'
            f'<span style="color: {tarih_rengi}; font-size: 12px;">{tarih_yazisi}</span></a>'
        )
        metin.setObjectName("lblHatirlaticiKartMetni")
        metin.setWordWrap(True)
        metin.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        metin.linkActivated.connect(lambda _baglanti: self.takvim.setSelectedDate(kayit.tarih))
        yerlesim.addWidget(metin)
        if kayit.odendi:
            etiket = QLabel("Ödendi")
            etiket.setObjectName("lblHatirlaticiOdendi")
            yerlesim.addWidget(etiket, alignment=Qt.AlignLeft)
        else:
            dugme = QPushButton("Ödendi olarak işaretle")
            dugme.setObjectName("btnHatirlaticiOdendi")
            dugme.setCursor(Qt.PointingHandCursor)
            dugme.clicked.connect(lambda _tiklandi: self.odeme_istendi.emit(indeks))
            yerlesim.addWidget(dugme, alignment=Qt.AlignLeft)
        return kart
