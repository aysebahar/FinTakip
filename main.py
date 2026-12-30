import sys
from pathlib import Path

import PyQt5
from PyQt5.QtCore import QCoreApplication, QDate
from PyQt5.QtWidgets import QApplication, QMessageBox

from arayuz_stili import fintakip_ayarlari, kayitli_tema, mesaj_goster, uygulama_temasini_degistir
from aylik_harcama import AylikHarcamaLimiti
from finans_deposu import FinansDeposu, FinansKayitHatasi, FinansVerisi
from gosterge_paneli import butceyi_guncelle, pencereyi_hazirla, yenile
from hava_durumu import HavaDurumu
from islemler import islem_dugmelerini_bagla
from sayfalar import sayfalari_hazirla

if __name__ == "__main__":
    if sys.platform == "win32":
        # Qt'ye PyQt5 eklentilerinin klasörünü göster.
        eklenti_klasoru = Path(PyQt5.__file__).parent / "Qt5" / "plugins"
        QCoreApplication.addLibraryPath(str(eklenti_klasoru))

    uygulama = QApplication(sys.argv)
    uygulama_temasini_degistir(kayitli_tema())
    depo = FinansDeposu()
    uygulama.aboutToQuit.connect(depo.istemci.close)
    finans = FinansVerisi()
    son_kayit = FinansVerisi()
    profil = "misafir"
    surum = None
    uyari_gecmisi = {}
    islemler = finans.islemler

    def finans_kaydet():
        global son_kayit, surum
        try:
            if surum is None:
                raise FinansKayitHatasi("Finans kayıtlarını yeniden açmak için oturumu yeniden başlat.")
            yeni_surum = depo.kaydet(profil, surum, finans)
            if yeni_surum is not None:
                surum = yeni_surum
                son_kayit.uygula(finans)
                return True
            son_kayit, surum = depo.oku(profil)
            mesaj = "Bu hesabın kayıtları başka bir pencerede değişmiş. Son kayıtlar yüklendi. İşlemi yeniden dene."
        except FinansKayitHatasi as hata:
            mesaj = str(hata)

        finans.uygula(son_kayit)
        pencere.hatirlaticilar.yenile()
        ekranlari_yenile()
        ebeveyn = uygulama.activeModalWidget() or pencere
        mesaj_goster(ebeveyn, "Değişiklik kaydedilemedi", mesaj, QMessageBox.Warning)
        return False

    pencere = pencereyi_hazirla(finans.kategoriler, finans.hatirlaticilar, finans_kaydet)
    panel_ayarlari = fintakip_ayarlari()
    kayitli_donem = panel_ayarlari.value("arayuz/panel_donemi", "ay", type=str)
    pencere.cmbPanelDonemi.setCurrentIndex(max(0, pencere.cmbPanelDonemi.findData(kayitli_donem)))
    sayfalar, gelir_gider, butce, analiz = sayfalari_hazirla(pencere, finans, finans_kaydet)
    aylik_harcama_limiti = AylikHarcamaLimiti(pencere, islemler, finans.aylik_limitler, finans_kaydet)
    hava_durumu = HavaDurumu(pencere)

    def panel_butcesini_yenile():
        butceyi_guncelle(pencere, islemler, butce.limitler)

    def ekranlari_yenile():
        yenile(pencere, islemler)
        aylik_harcama_limiti.yenile()
        panel_butcesini_yenile()
        gelir_gider.kategorileri_guncelle()
        gelir_gider.tabloyu_doldur()
        butce.yenile()
        analiz.yenile()

    def finans_oturumunu_ac(yeni_profil):
        global profil, son_kayit, surum
        profil = yeni_profil
        hata_mesaji = None
        try:
            son_kayit, surum = depo.oturumu_ac(profil)
        except FinansKayitHatasi as hata:
            son_kayit, surum = FinansVerisi(), None
            hata_mesaji = str(hata)

        finans.uygula(son_kayit)
        pencere.statusBar().clearMessage()
        pencere.bildirilmis_kategori_limitleri = uyari_gecmisi.setdefault(profil, set())
        gelir_gider.oturumu_sifirla()
        butce.oturumu_sifirla()
        analiz.oturumu_sifirla()
        pencere.calPanelTakvimi.setSelectedDate(QDate.currentDate())
        pencere.hatirlaticilar.yenile()
        ekranlari_yenile()
        if hata_mesaji:
            mesaj_goster(pencere, "Finans kayıtları açılamadı", hata_mesaji, QMessageBox.Warning)

    def paneli_yenile():
        sayfalar.setCurrentWidget(pencere.sayfaGostergePaneli)
        yenile(pencere, islemler)
        aylik_harcama_limiti.yenile()
        pencere.statusBar().showMessage("Gösterge paneli yenilendi.", 2500)
        panel_butcesini_yenile()

    def panelden_butceyi_ac():
        butce.dtButceAyi.setDate(QDate.currentDate())
        sayfalar.setCurrentWidget(butce)

    def kategori_uyarisini_ac(kategori):
        butce.cmbKategoriTuru.setCurrentText("Gider")
        panelden_butceyi_ac()
        butce.kategoriyi_sec(kategori)

    def panel_donemi_degisti():
        panel_ayarlari.setValue("arayuz/panel_donemi", pencere.cmbPanelDonemi.currentData())
        panel_ayarlari.sync()
        yenile(pencere, islemler)

    pencere.btnFinTakip.clicked.connect(paneli_yenile)
    pencere.btnPanelButce.clicked.connect(panelden_butceyi_ac)
    pencere.btnPanelHizliButce.clicked.connect(panelden_butceyi_ac)
    pencere.butce_uyarisi_secildi.connect(kategori_uyarisini_ac)
    pencere.btnPanelTumIslemler.clicked.connect(pencere.btnGelirGider.click)
    pencere.btnPanelRapor.clicked.connect(pencere.btnAnalizRapor.click)
    pencere.cmbPanelDonemi.currentIndexChanged.connect(panel_donemi_degisti)
    butce.limitler_degisti.connect(panel_butcesini_yenile)
    pencere.tema_degisti.connect(ekranlari_yenile)
    pencere.profil_menusu.oturum_degisti.connect(finans_oturumunu_ac)
    islem_dugmelerini_bagla(pencere, gelir_gider, islemler, finans.kategoriler, finans_kaydet, ekranlari_yenile)

    pencere.showMaximized()
    finans_oturumunu_ac(profil)
    sys.exit(uygulama.exec_())
