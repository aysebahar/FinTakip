from pathlib import Path
from html import escape

from PyQt5 import uic
from PyQt5.QtCore import QDate, QLocale, QRect, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter, QTextCharFormat
from PyQt5.QtWidgets import (
    QBoxLayout, QHeaderView, QLabel, QMainWindow, QProgressBar, QPushButton, QStyle,
    QStyledItemDelegate, QStyleOptionViewItem,
)

from arayuz_stili import etkin_tema, kategori_uyari_stilini_uygula, tasarimci_stilini_uygula, tema_rengi, temayi_uygula
from hatirlaticilar import Hatirlaticilar
from islemler import (
    aylik_ozet, islem_ayi_uyuyor, islem_ozeti, islem_tarihi, kategori_limit_durumu, kategori_limit_yuzdesi,
    para_yazisi, tablo_satirlarini_yaz, tarih_sirasina_diz,
)


DOSYA_KLASORU = Path(__file__).resolve().parent
ISLEM_LISTE_ROLU = Qt.UserRole + 1


class GostergePaneli(QMainWindow):
    tema_degisti = pyqtSignal()
    butce_uyarisi_secildi = pyqtSignal(str)

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        if hasattr(self, "frmOrtakUst"):
            self.boyutu_uygula(olay.size().width())

    def boyutu_uygula(self, genislik):
        genis = genislik >= 1440
        baslik_dar = genislik < 970
        dar = genislik < 1080
        menu_genisligi = min(328, 270 + (genislik - 1440) // 12) if genis else 235
        self.frmSolMenu.setFixedWidth(menu_genisligi)
        self.lytOrtakUst.setDirection(QBoxLayout.TopToBottom if baslik_dar else QBoxLayout.LeftToRight)
        yatay_bosluk = (25 if genis else 20) + max(0, (genislik - 2150) // 2)
        self.lytOrtakUst.setContentsMargins(yatay_bosluk, 18 if genis else 15, yatay_bosluk, 12)
        self.lytIcerik.setContentsMargins(yatay_bosluk, 3, yatay_bosluk, 24)

        if getattr(self, "_genis_panel", None) != genis:
            self._genis_panel = genis
            for alan in (self.frmSolMenu, self.frmOrtakUst, self.frmIcerik):
                alan.setProperty("genisPencere", genis)
                tasarimci_stilini_uygula(alan, menu=alan is self.frmSolMenu)
            self.verticalLayout_2.setSpacing(9 if genis else 6)
            self.verticalLayout_2.setContentsMargins(17 if genis else 14, 18, 17 if genis else 14, 18)
            self.lblProfilAvatar.setFixedSize(48 if genis else 40, 48 if genis else 40)
            self.lblHavaSimge.setFixedSize(40 if genis else 32, 40 if genis else 32)
            self.frmPanelProfil.setMinimumSize(186 if genis else 152, 80 if genis else 65)
            self.frmHavaDurumu.setMinimumSize(220 if genis else 181, 80 if genis else 65)
            self.frmHarcamaKarti.setMinimumHeight(139 if genis else 106)
            self.grafikPanelAylik.setMinimumHeight(258 if genis else 211)
            self.calPanelTakvimi.setMinimumHeight(238 if genis else 190)
            for yerlesim in (self.lytPanelSol, self.lytPanelSag, self.lytPanelGovde):
                yerlesim.setSpacing(18 if genis else 14)
            self.tblSonIslemler.verticalHeader().setDefaultSectionSize(56 if genis else 47)
            self.islem_tablosu_yuksekligini_ayarla()
            if hasattr(self, "profil_menusu"):
                self.profil_menusu.karti_guncelle()

        govde = self.lytPanelGovde
        yon = QBoxLayout.TopToBottom if dar else QBoxLayout.LeftToRight
        if govde.direction() != yon:
            govde.setDirection(yon)
            kaynak, hedef = (self.lytPanelSag, self.lytPanelSol) if dar else (self.lytPanelSol, self.lytPanelSag)
            ilk_konum = 2 if dar else 0
            kartlar = (self.frmPanelHizliIslemler, self.frmSonIslemler, self.frmButceBildirimleri)
            for konum, kart in enumerate(kartlar, start=ilk_konum):
                kaynak.removeWidget(kart)
                hedef.insertWidget(konum, kart)

        self.wgtPanelSag.setMaximumWidth(16777215 if dar else 595)
        for sayfa in getattr(self, "finans_sayfalari", ()):
            sayfa.boyutu_uygula(genislik, yatay_bosluk)

    def renkleri_guncelle(self):
        tasarimci_stilini_uygula(self.frmSolMenu, menu=True)
        for alan in (self.wgtAnaAlan, self.frmOrtakUst, self.frmIcerik):
            tasarimci_stilini_uygula(alan)
        link_rengi = tema_rengi("#68485E")
        self.lblHavaKaynak.setText(
            f'<a href="https://open-meteo.com/" style="color:{link_rengi};">Open-Meteo</a>'
        )
        hafta_sonu = QTextCharFormat()
        hafta_sonu.setForeground(QColor(tema_rengi("#A63248")))
        for gun in (Qt.Saturday, Qt.Sunday):
            self.calPanelTakvimi.setWeekdayTextFormat(gun, hafta_sonu)
        dugme_gorunumu = Qt.ToolButtonIconOnly if etkin_tema() == "ana" else Qt.ToolButtonTextOnly
        self.btnHatirlaticiMenu.setToolButtonStyle(dugme_gorunumu)
        self.boyutu_uygula(self.width())
        for sayfa in getattr(self, "finans_sayfalari", ()):
            temayi_uygula(sayfa, self.width() >= 1440, zorla=True)
        self.hatirlaticilar.yenile()
        self.tema_degisti.emit()

    def islem_tablosu_yuksekligini_ayarla(self):
        tablo = self.tblSonIslemler
        tablo.setFixedHeight(sum(tablo.rowHeight(satir) for satir in range(tablo.rowCount())))


class SonIslemGorunumu(QStyledItemDelegate):
    def paint(self, cizici, secenek, indeks):
        kayit = indeks.data(ISLEM_LISTE_ROLU)
        if kayit is None:
            super().paint(cizici, secenek, indeks)
            return

        temel = QStyleOptionViewItem(secenek)
        self.initStyleOption(temel, indeks)
        temel.text = ""
        temel.widget.style().drawControl(QStyle.CE_ItemViewItem, temel, cizici, temel.widget)

        aciklama, tarih, kategori, tur = kayit
        alan = temel.rect.adjusted(8, 0, -6, 0)
        boyut = 33 if alan.height() >= 52 else 28
        simge = QRect(alan.left(), alan.center().y() - boyut // 2, boyut, boyut)
        cizici.save()
        cizici.setRenderHint(QPainter.Antialiasing)
        cizici.setPen(Qt.NoPen)
        arka_plan = "#E2F0E9" if tur == "gelir" else "#F1E2EC"
        cizici.setBrush(QColor(tema_rengi(arka_plan, "background")))
        cizici.drawRoundedRect(simge, 8, 8)
        cizici.setPen(QColor(tema_rengi("#246348" if tur == "gelir" else "#714663")))
        kalin = QFont(temel.font)
        kalin.setBold(True)
        cizici.setFont(kalin)
        cizici.drawText(simge, Qt.AlignCenter, kategori[:1].upper())

        metin_alani = alan.adjusted(boyut + 9, 0, 0, 0)
        metrik = QFontMetrics(kalin)
        metin = metrik.elidedText(aciklama or kategori, Qt.ElideRight, max(0, metin_alani.width()))
        cizici.setPen(QColor(tema_rengi("#382B36")))
        ust = metin_alani.adjusted(0, 3, 0, -metin_alani.height() // 2)
        cizici.drawText(ust, Qt.AlignLeft | Qt.AlignBottom, metin)
        alt = metin_alani.adjusted(0, metin_alani.height() // 2 + 2, 0, -3)
        kucuk = QFont(temel.font)
        kucuk.setPixelSize(12 if boyut == 33 else 10)
        cizici.setFont(kucuk)
        cizici.setPen(QColor(tema_rengi("#6C5264")))
        cizici.drawText(alt, Qt.AlignLeft | Qt.AlignTop, tarih)
        cizici.restore()


def pencereyi_hazirla(kategoriler=None, hatirlatici_kayitlari=None, finans_kaydet=None):
    pencere = uic.loadUi(str(DOSYA_KLASORU / "gosterge_paneli.ui"), GostergePaneli())
    tablo = pencere.tblSonIslemler
    tablo.setColumnHidden(0, True)  # Düzenleme için kullanılan kayıt indeksi bu sütunda tutulur.
    tablo.setColumnHidden(2, True)
    tablo.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
    tablo.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
    tablo.setItemDelegateForColumn(1, SonIslemGorunumu(tablo))

    pencere.cmbPanelDonemi.setItemData(0, "ay")
    pencere.cmbPanelDonemi.setItemData(1, "tum")
    pencere.hatirlaticilar = Hatirlaticilar(pencere, kategoriler, hatirlatici_kayitlari, finans_kaydet)
    pencere.bildirilmis_kategori_limitleri = set()
    pencere.frmButceBildirimleri.hide()
    pencere.boyutu_uygula(pencere.width())
    return pencere


def yenile(pencere, islemler):
    bugun = QDate.currentDate()
    turkce = QLocale(QLocale.Turkish, QLocale.Turkey)
    pencere.lblPanelTarihi.setText(turkce.toString(bugun, "d MMMM yyyy, dddd"))
    ay_yazisi = turkce.toString(bugun, "MMMM yyyy")
    bu_ay = pencere.cmbPanelDonemi.currentData() != "tum"
    donem_yazisi = ay_yazisi if bu_ay else "Tüm zamanlar"
    pencere.lblPanelGrafikDonemi.setText(donem_yazisi)
    pencere.lblPanelKategoriDonem.setText(donem_yazisi)
    pencere.lblHizliIslemlerDonem.setText(ay_yazisi)

    sirali_kayitlar = tarih_sirasina_diz(islemler)
    ay_kayitlari = [
        (indeks, islem) for indeks, islem in sirali_kayitlar if islem_ayi_uyuyor(islem_tarihi(islem), bugun)
    ]
    ay_ozeti = islem_ozeti(islem for _, islem in ay_kayitlari)
    ay_geliri, ay_gideri, _ = ay_ozeti
    pencere.lblPanelAyGelir.setText(para_yazisi(ay_geliri))
    pencere.lblPanelAyGider.setText(para_yazisi(ay_gideri))

    kayitlar = ay_kayitlari if bu_ay else sirali_kayitlar
    gelir, gider, kategori_toplamlari = ay_ozeti if bu_ay else islem_ozeti(islemler)
    pencere.lblGelirTutar.setText(para_yazisi(gelir))
    pencere.lblGiderTutar.setText(para_yazisi(gider))
    pencere.lblBakiyeTutar.setText(para_yazisi(gelir - gider))
    pencere.lblSonIslemlerBos.setText("Bu ay işlem kaydı yok." if bu_ay else "Henüz işlem kaydı yok.")
    son_islemleri_guncelle(pencere, kayitlar[:5])
    donem_grafigini_guncelle(pencere.grafikPanelAylik, kayitlar, bugun, bu_ay)
    harcama_grafigini_guncelle(pencere, gider, kategori_toplamlari)


def son_islemleri_guncelle(pencere, son_islemler):
    tablo = pencere.tblSonIslemler
    tablo_satirlarini_yaz(tablo, son_islemler)
    for satir, (_, islem) in enumerate(son_islemler):
        tarih, aciklama, kategori, tur = islem[:4]
        hucre = tablo.item(satir, 1)
        hucre.setText(f"{aciklama or kategori}\n{tarih}")
        hucre.setData(ISLEM_LISTE_ROLU, (aciklama, tarih, kategori, tur))
        hucre.setToolTip(f"{aciklama or kategori}\n{tarih} · {kategori}")
        hucre.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)

    pencere.islem_tablosu_yuksekligini_ayarla()
    tablo.setVisible(bool(son_islemler))
    pencere.lblSonIslemlerBos.setVisible(not son_islemler)


def donem_grafigini_guncelle(grafik, kayitlar, bugun, bu_ay):
    tarihli_islemler = [(islem_tarihi(islem), islem) for _, islem in kayitlar]
    tarihli_islemler = [(tarih, islem) for tarih, islem in tarihli_islemler if tarih.isValid()]
    ilk_tarih = tarihli_islemler[-1][0] if tarihli_islemler else bugun
    son_tarih = tarihli_islemler[0][0] if tarihli_islemler else bugun
    ilk_ay = QDate(ilk_tarih.year(), ilk_tarih.month(), 1)
    ay_sayisi = (son_tarih.year() - ilk_ay.year()) * 12 + son_tarih.month() - ilk_ay.month() + 1
    donemler = {}
    for tarih, islem in tarihli_islemler:
        if bu_ay:
            donem = (tarih.day() - 1) // 7
        else:
            donem = (tarih.year() - ilk_ay.year()) * 12 + tarih.month() - ilk_ay.month()
        gelir, gider = donemler.get(donem, (0, 0))
        tur, tutar = islem[3:5]
        if tur == "gelir":
            donemler[donem] = (gelir + tutar, gider)
        elif tur == "gider":
            donemler[donem] = (gelir, gider + tutar)

    if bu_ay:
        grafik.haftalik_verileri_guncelle(bugun.daysInMonth(), donemler)
    else:
        grafik.verileri_guncelle(ilk_ay, ay_sayisi, donemler)


def butceyi_guncelle(pencere, islemler, limitler):
    bugun = QDate.currentDate()
    donem = bugun.year(), bugun.month()
    _, _, harcamalar = aylik_ozet(islemler, bugun)
    oranlar = [
        (kategori_limit_yuzdesi(harcamalar.get(kategori, 0), limit), kategori, limit)
        for (yil, ay, kategori), limit in limitler.items()
        if (yil, ay) == donem and limit > 0
    ]
    cubuk = pencere.prgPanelButce
    cubuk.setVisible(bool(oranlar))
    pencere.lblPanelButceYuzde.setVisible(bool(oranlar))
    butce_bildirimlerini_guncelle(pencere, donem, oranlar)
    if not oranlar:
        pencere.lblPanelButceDurumu.setText("Bu ay için kategori limiti belirlenmedi.")
        return

    yuzde, kategori, limit = max(oranlar)
    pencere.lblPanelButceDurumu.setText(f"{kategori} · {para_yazisi(harcamalar.get(kategori, 0))} / {para_yazisi(limit)}")
    pencere.lblPanelButceYuzde.setText(f"%{yuzde}")
    cubuk.setValue(min(yuzde, 100))
    durum = kategori_limit_durumu(yuzde)
    kategori_uyari_stilini_uygula(cubuk, durum)
    kategori_uyari_stilini_uygula(pencere.lblPanelButceYuzde, durum)


def butce_bildirimlerini_guncelle(pencere, donem, oranlar):
    duzen = pencere.lytButceBildirimKartlari
    while duzen.count():
        eski = duzen.takeAt(0).widget()
        eski.hide()
        eski.deleteLater()

    yeni_kirmizi_uyarilar = []
    for yuzde, kategori, _ in sorted(oranlar, reverse=True):
        durum = kategori_limit_durumu(yuzde)
        if durum == "normal":
            continue
        alt_yazi = "Bütçe limiti doldu" if durum == "doldu" else "Bütçe limitine yaklaşıldı"
        dugme = QPushButton(pencere.frmButceBildirimleri)
        dugme.setObjectName("btnKategoriUyarisi")
        dugme.setProperty("kategoriUyari", durum)
        dugme.setCursor(Qt.PointingHandCursor)
        dugme.ensurePolished()
        ad = QFontMetrics(dugme.font()).elidedText(kategori, Qt.ElideRight, 155)
        dugme.setText(f"{ad} · %{yuzde}\n{alt_yazi}")
        dugme.setAccessibleName(f"{kategori}, yüzde {yuzde}. {alt_yazi}. Kategoriyi aç.")
        dugme.setToolTip(f"<span>{escape(kategori)} · %{yuzde}<br>Kategoriyi aç</span>")
        dugme.clicked.connect(lambda _tiklandi, ad=kategori: pencere.butce_uyarisi_secildi.emit(ad))
        duzen.addWidget(dugme)

        anahtar = (*donem, kategori)
        if durum == "doldu" and anahtar not in pencere.bildirilmis_kategori_limitleri:
            pencere.bildirilmis_kategori_limitleri.add(anahtar)
            yeni_kirmizi_uyarilar.append(kategori)

    pencere.frmButceBildirimleri.setVisible(bool(duzen.count()))
    if yeni_kirmizi_uyarilar:
        mesaj = ", ".join(yeni_kirmizi_uyarilar)
        pencere.statusBar().showMessage(f"Bütçe limiti doldu: {mesaj}", 6500)


def harcama_grafigini_guncelle(pencere, gider, kategori_toplamlari):
    grafik_duzeni = pencere.lytHarcamaGrafigi
    while grafik_duzeni.count() > 0:
        eski_widget = grafik_duzeni.takeAt(0).widget()
        eski_widget.hide()
        eski_widget.deleteLater()

    pencere.lblPanelKategoriBos.setVisible(not gider)
    if not gider:
        return

    sirali_kategoriler = sorted(kategori_toplamlari.items(), key=lambda kayit: kayit[1], reverse=True)
    for kategori, tutar in sirali_kategoriler:
        etiket = QLabel(f"{kategori} · {para_yazisi(tutar)}")
        etiket.setTextFormat(Qt.PlainText)
        grafik_duzeni.addWidget(etiket)

        yuzde = round(tutar / gider * 100)
        cubuk = QProgressBar()
        cubuk.setRange(0, 100)
        cubuk.setValue(yuzde)
        cubuk.setTextVisible(False)
        cubuk.setFixedHeight(7)
        grafik_duzeni.addWidget(cubuk)
