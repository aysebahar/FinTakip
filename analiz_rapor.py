import csv
from io import StringIO
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QDate, QIODevice, QLocale, QSaveFile, QSignalBlocker, Qt, QTimer
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtWidgets import QBoxLayout, QFileDialog, QHeaderView, QMessageBox, QTableWidgetItem, QWidget

from arayuz_stili import mesaj_goster, temayi_uygula
from islemler import islem_tarihi, para_yazisi, tarih_sirasina_diz
from rapor_grafikleri import dilim_rengi, gider_payi_yazisi


def csv_metni(metin):
    if metin.lstrip().startswith(("=", "+", "-", "@")) or metin.startswith(("\t", "\r", "\n")):
        return "'" + metin
    return metin


class AnalizRapor(QWidget):
    def __init__(self, islemler):
        super().__init__()
        self.islemler = islemler
        self.rapor_islemleri = []

        uic.loadUi(str(Path(__file__).with_suffix(".ui")), self)
        self.setAttribute(Qt.WA_StyledBackground)
        temayi_uygula(self)
        turkce = QLocale(QLocale.Turkish, QLocale.Turkey)
        for kutu in (self.dtRaporBaslangic, self.dtRaporBitis):
            kutu.setLocale(turkce)
        self.oturumu_sifirla()

        baslik = self.tblKategoriGiderleri.horizontalHeader()
        baslik.setSectionResizeMode(QHeaderView.ResizeToContents)
        baslik.setSectionResizeMode(0, QHeaderView.Stretch)
        self.lblRaporKategori.setTextFormat(Qt.PlainText)
        self.btnAnalizEt.clicked.connect(self.filtreyi_uygula)
        self.btnRaporCsv.clicked.connect(self.csv_disa_aktar)
        self.yenile()

    def oturumu_sifirla(self):
        bugun = QDate.currentDate()
        ilk_ay = QDate(bugun.year(), bugun.month(), 1)
        baslangic = ilk_ay.addMonths(-3)
        bitis = ilk_ay.addMonths(1).addDays(-1)
        self.dtRaporBaslangic.setDate(baslangic)
        self.dtRaporBitis.setDate(bitis)
        self.cmbRaporKategori.setCurrentIndex(0)
        self.lblRaporHata.hide()
        self.filtre = (baslangic, bitis, None)

    def boyutu_uygula(self, pencere_genisligi, kenar_boslugu):
        dar = pencere_genisligi < 1080
        genis = pencere_genisligi >= 1440
        self.lytRaporGenislik.setContentsMargins(kenar_boslugu, 3, kenar_boslugu, 24)
        temayi_uygula(self, genis)
        if getattr(self, "_yerlesim_modu", None) == (dar, genis):
            return

        self._yerlesim_modu = dar, genis
        yon = QBoxLayout.TopToBottom if dar else QBoxLayout.LeftToRight
        for yerlesim in (self.lytRaporFiltreAlanlari, self.lytRaporKarsilastirma, self.lytRaporDagilim):
            yerlesim.setDirection(yon)
            yerlesim.setSpacing(17 if genis else 14)
        self.frmRaporOzet.setMaximumWidth(16777215 if dar else (475 if genis else 325))
        self.grafikRaporCubuk.setMinimumHeight(285 if genis else 225)
        self.grafikRaporPasta.setMinimumHeight(270 if genis else 220)
        self.tblKategoriGiderleri.setMinimumHeight(205 if genis else 170)
        self.tblKategoriGiderleri.verticalHeader().setDefaultSectionSize(42 if genis else 34)
        QTimer.singleShot(0, self.kaydirma_alanini_guncelle)

    def kaydirma_alanini_guncelle(self):
        self.lytRaporGenislik.activate()
        self.scrRapor.updateGeometry()

    def kategorileri_guncelle(self):
        kutu = self.cmbRaporKategori
        secim = kutu.currentData()
        kategoriler = {islem[2] for islem in self.islemler}
        kategoriler.update(ad for ad in (secim, self.filtre[2]) if ad)
        with QSignalBlocker(kutu):
            kutu.clear()
            kutu.addItem("Tüm kategoriler")
            for kategori in sorted(kategoriler, key=str.casefold):
                kutu.addItem(kategori, kategori)
            kutu.setCurrentIndex(max(0, kutu.findData(secim)))

    def filtreyi_uygula(self):
        baslangic = self.dtRaporBaslangic.date()
        bitis = self.dtRaporBitis.date()
        if baslangic > bitis:
            self.lblRaporHata.setText("Başlangıç tarihi bitiş tarihinden sonra olamaz.")
            self.lblRaporHata.show()
            return False

        self.lblRaporHata.hide()
        self.filtre = (baslangic, bitis, self.cmbRaporKategori.currentData())
        self.yenile()
        return True

    def yenile(self):
        self.kategorileri_guncelle()
        baslangic, bitis, filtre_kategori = self.filtre
        ay_sayisi = (bitis.year() - baslangic.year()) * 12 + bitis.month() - baslangic.month() + 1
        ayliklar = {}
        kategori_giderleri = {}
        self.rapor_islemleri = []
        gelir = gider = 0

        for islem in self.islemler:
            tarih = islem_tarihi(islem)
            kategori, tur, tutar = islem[2:5]
            if not baslangic <= tarih <= bitis or (filtre_kategori and kategori != filtre_kategori):
                continue
            self.rapor_islemleri.append(islem)
            ay = (tarih.year() - baslangic.year()) * 12 + tarih.month() - baslangic.month()
            ay_geliri, ay_gideri = ayliklar.get(ay, (0, 0))
            if tur == "gelir":
                gelir += tutar
                ayliklar[ay] = (ay_geliri + tutar, ay_gideri)
            elif tur == "gider":
                gider += tutar
                ayliklar[ay] = (ay_geliri, ay_gideri + tutar)
                kategori_giderleri[kategori] = kategori_giderleri.get(kategori, 0) + tutar

        giderler = sorted(kategori_giderleri.items(), key=lambda kayit: kayit[1], reverse=True)
        self.ozeti_guncelle(baslangic, bitis, ay_sayisi, gelir, gider, giderler)
        self.kategori_tablosunu_guncelle(giderler, gider)
        self.grafikRaporCubuk.verileri_guncelle(
            QDate(baslangic.year(), baslangic.month(), 1), ay_sayisi, ayliklar
        )
        self.grafikRaporPasta.verileri_guncelle(giderler)

    def ozeti_guncelle(self, baslangic, bitis, ay_sayisi, gelir, gider, giderler):
        net = gelir - gider
        yuzde = f"%{net / gelir * 100:.1f}".replace(".", ",") if gelir else "—"
        self.lblRaporAralik.setText(
            f"{baslangic.toString('dd.MM.yyyy')} – {bitis.toString('dd.MM.yyyy')}"
        )
        self.lblRaporGelir.setText(para_yazisi(gelir))
        self.lblRaporGider.setText(para_yazisi(gider))
        self.lblRaporBakiye.setText(para_yazisi(net))
        self.lblRaporOrtalama.setText(para_yazisi(gider / ay_sayisi))
        self.lblRaporKategori.setText(giderler[0][0] if giderler else "—")
        self.lblRaporTasarruf.setText(yuzde)
        self.lblRaporIslemSayisi.setText(str(len(self.rapor_islemleri)))

    def kategori_tablosunu_guncelle(self, giderler, gider):
        tablo = self.tblKategoriGiderleri
        tablo.setRowCount(len(giderler))
        self.lblRaporBos.setVisible(not giderler)
        for satir, (kategori, tutar) in enumerate(giderler):
            renk = QPixmap(12, 12)
            renk.fill(dilim_rengi(satir))
            tablo.setItem(satir, 0, QTableWidgetItem(QIcon(renk), kategori))
            pay = gider_payi_yazisi(tutar, gider)
            for sutun, metin in enumerate((para_yazisi(tutar), pay), start=1):
                hucre = QTableWidgetItem(metin)
                hucre.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                tablo.setItem(satir, sutun, hucre)

    def csv_disa_aktar(self):
        if not self.filtreyi_uygula():
            return
        if not self.rapor_islemleri:
            self.lblRaporHata.setText("Bu seçimde dışa aktarılacak işlem yok.")
            self.lblRaporHata.show()
            return

        baslangic, bitis, _ = self.filtre
        varsayilan_ad = f"FinTakip-{baslangic.toString(Qt.ISODate)}_{bitis.toString(Qt.ISODate)}.csv"
        dosya, _ = QFileDialog.getSaveFileName(
            self, "İşlemleri CSV Olarak Dışa Aktar", varsayilan_ad, "CSV dosyası (*.csv)"
        )
        if not dosya:
            return
        if not dosya.lower().endswith(".csv"):
            dosya += ".csv"

        cikti = StringIO(newline="")
        yazici = csv.writer(cikti, delimiter=";")
        yazici.writerow(("Tarih", "Açıklama", "Kategori", "Tür", "Tutar (TL)"))
        for _, islem in tarih_sirasina_diz(self.rapor_islemleri, yeniden_eskiye=False):
            tarih, aciklama, kategori, tur, tutar = islem[:5]
            yazici.writerow((
                tarih, csv_metni(aciklama), csv_metni(kategori), tur.capitalize(),
                f"{tutar:.2f}".replace(".", ","),
            ))

        belge = QSaveFile(dosya)
        veri = cikti.getvalue().encode("utf-8-sig")
        if not belge.open(QIODevice.WriteOnly) or belge.write(veri) != len(veri) or not belge.commit():
            mesaj_goster(self, "Rapor kaydedilemedi", belge.errorString(), QMessageBox.Warning)
            return

        self.lblRaporHata.hide()
        mesaj_goster(self, "Rapor kaydedildi", f"{len(self.rapor_islemleri)} işlem CSV’ye aktarıldı.")
