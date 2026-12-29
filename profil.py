from html import escape
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFontMetrics
from PyQt5.QtWidgets import QActionGroup, QDialog, QMenu

from arayuz_stili import (
    TEMA_ADLARI, etkin_tema, fintakip_ayarlari, temayi_uygula, uygulama_temasini_degistir,
)
from hesaplar import EN_AZ_PAROLA_UZUNLUGU, HesapDeposu, YerelHesap, hesap_alanlarini_dogrula, yeni_parolayi_dogrula


class HesapFormu(QDialog):
    def __init__(self, ebeveyn, depolar, *, rol="kullanici", aktif_hesap=None):
        super().__init__(ebeveyn)
        uic.loadUi(str(Path(__file__).with_name("hesap_formu.ui")), self)
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.depolar = depolar
        self.rol = rol
        self.aktif_hesap = aktif_hesap
        self.sonuc = None

        if aktif_hesap is not None:
            self.txtHesapAd.setText(aktif_hesap.gorunen_ad)
            self.txtHesapKullanici.setText(aktif_hesap.kullanici_adi)
        for alan in (self.txtHesapAd, self.txtHesapKullanici, self.txtHesapParola,
                     self.txtHesapYeniParola, self.txtHesapParolaTekrar):
            alan.textChanged.connect(self.lblHesapHata.hide)
        self.btnHesapVazgec.clicked.connect(self.reject)
        self.btnHesapOnay.clicked.connect(self.onayla)
        self.btnHesapRol.clicked.connect(self.rol_degistir)
        self.btnHesapKurulum.clicked.connect(self.kurulum_gecisini_yap)
        self.modu_goster("duzenle" if aktif_hesap else "giris")
        temayi_uygula(self)

    def modu_goster(self, mod):
        self.mod = mod
        giris = mod == "giris"
        kurulum = mod == "kurulum"
        yonetici = self.rol == "yonetici"
        rol_adi = "Yönetici" if yonetici else "Kullanıcı"
        parola_notu = f"Yeni parola en az {EN_AZ_PAROLA_UZUNLUGU} karakter olmalı."
        baslik, dugme, aciklama = {
            "giris": (f"{rol_adi} girişi", "Giriş yap", ""),
            "kurulum": (f"{rol_adi} hesabı oluştur", "Hesabı oluştur", parola_notu),
            "duzenle": ("Hesabı düzenle", "Kaydet", f"Parolayı değiştirmek isteğe bağlı. {parola_notu}"),
        }[mod]
        self.setWindowTitle(baslik)
        self.lblHesapBaslik.setText(baslik)
        self.btnHesapOnay.setText(dugme)
        self.lblHesapAciklama.setText(aciklama)
        self.lblHesapAciklama.setVisible(bool(aciklama))
        for alan in (self.lblHesapAd, self.txtHesapAd, self.lblHesapYeniParola, self.txtHesapYeniParola,
                     self.lblHesapParolaTekrar, self.txtHesapParolaTekrar):
            alan.setVisible(not giris)
        self.lblHesapParola.setVisible(not kurulum)
        self.txtHesapParola.setVisible(not kurulum)
        self.lblHesapParola.setText("Mevcut parola" if mod == "duzenle" else "Parola")
        self.lblHesapYeniParola.setText("Parola" if kurulum else "Yeni parola")
        self.btnHesapRol.setVisible(giris)
        self.btnHesapRol.setText("Kullanıcı girişine dön" if yonetici else "Yönetici girişine geç")
        kurulum_acik = not yonetici or not self.depolar[self.rol].kayit_var_mi()
        self.btnHesapKurulum.setVisible(kurulum or (giris and kurulum_acik))
        self.btnHesapKurulum.setText("Girişe dön" if kurulum else f"{rol_adi} hesabı oluştur")
        for alan in (self.txtHesapParola, self.txtHesapYeniParola, self.txtHesapParolaTekrar):
            alan.clear()
        self.lblHesapHata.hide()
        (self.txtHesapKullanici if giris else self.txtHesapAd).setFocus()
        self.adjustSize()

    def rol_degistir(self):
        self.rol = "kullanici" if self.rol == "yonetici" else "yonetici"
        self.txtHesapKullanici.clear()
        self.txtHesapAd.clear()
        self.modu_goster("giris")

    def kurulum_gecisini_yap(self):
        self.modu_goster("giris" if self.mod == "kurulum" else "kurulum")

    def onayla(self):
        kullanici = self.txtHesapKullanici.text().strip()
        parola = self.txtHesapParola.text()
        try:
            depo = self.depolar[self.rol]
            if self.mod == "giris":
                hesap = depo.oku(kullanici)
                if hesap is None and not depo.kayit_var_mi():
                    raise ValueError("Bu giriş türü için önce bir hesap oluştur.")
                if hesap is None or not hesap.parola_dogru_mu(parola):
                    self.txtHesapParola.clear()
                    self.txtHesapParola.setFocus()
                    raise ValueError("Kullanıcı adı veya parola hatalı.")
            else:
                hesap = self.degisen_hesap(kullanici, parola)
                depo.kaydet(hesap, self.aktif_hesap)
        except (OverflowError, ValueError) as hata:
            self.lblHesapHata.setText(str(hata))
            self.lblHesapHata.show()
            return
        self.sonuc = hesap
        self.accept()

    def degisen_hesap(self, kullanici, parola):
        ad = self.txtHesapAd.text().strip()
        yeni_parola = self.txtHesapYeniParola.text()
        tekrar = self.txtHesapParolaTekrar.text()
        hesap_alanlarini_dogrula(kullanici, ad)
        if self.mod == "kurulum":
            yeni_parolayi_dogrula(yeni_parola, tekrar)
            return YerelHesap.olustur(kullanici, ad, yeni_parola)

        if not self.aktif_hesap.parola_dogru_mu(parola):
            self.txtHesapParola.clear()
            self.txtHesapParola.setFocus()
            raise ValueError("Mevcut parola doğru değil.")
        if yeni_parola or tekrar:
            yeni_parolayi_dogrula(yeni_parola, tekrar)
        return self.aktif_hesap.guncelle(kullanici, ad, yeni_parola)


class ProfilMenusu(QObject):
    oturum_degisti = pyqtSignal(str)

    def __init__(self, pencere):
        super().__init__(pencere)
        self.pencere = pencere
        self.depolar = {rol: HesapDeposu(rol) for rol in ("kullanici", "yonetici")}
        self.ayarlar = fintakip_ayarlari()
        self.aktif_hesap = None
        self.aktif_rol = None
        self.menu = QMenu(pencere.btnProfilMenu)
        self.giris = self.menu.addAction("Giriş yap", self.giris_ac)
        self.duzenle = self.menu.addAction("Hesabı düzenle", self.duzenleme_ac)
        self.cikis = self.menu.addAction("Çıkış yap", self.cikis_yap)
        self.menu.addSeparator()
        tema_menusu = self.menu.addMenu("Tema ayarları")
        secenekler = QActionGroup(tema_menusu)
        secenekler.setExclusive(True)
        for anahtar, ad in TEMA_ADLARI.items():
            eylem = tema_menusu.addAction(ad)
            eylem.setData(anahtar)
            eylem.setCheckable(True)
            secenekler.addAction(eylem)
            eylem.setChecked(anahtar == etkin_tema())
        secenekler.triggered.connect(self.tema_sec)
        pencere.btnProfilMenu.setMenu(self.menu)
        self.menu.aboutToShow.connect(self.profil_guncelle)
        self.profil_guncelle()

    def tema_sec(self, eylem):
        tema = eylem.data()
        QTimer.singleShot(0, lambda: self.temayi_guncelle(tema))

    def temayi_guncelle(self, tema):
        uygulama_temasini_degistir(tema)
        self.pencere.renkleri_guncelle()
        self.ayarlar.setValue("arayuz/tema", tema)
        self.ayarlar.sync()

    def profil_guncelle(self):
        hesap = self.aktif_hesap
        self.karti_guncelle()
        if self.pencere.stkSayfalar.currentWidget() is self.pencere.sayfaGostergePaneli:
            self.selamlamayi_guncelle()
        self.giris.setVisible(hesap is None)
        self.duzenle.setEnabled(hesap is not None)
        self.cikis.setVisible(hesap is not None)

    def selamlamayi_guncelle(self):
        hesap = self.aktif_hesap
        self.pencere.lblUstBaslik.setText(f"Merhaba, {hesap.gorunen_ad}" if hesap else "Merhaba")

    def karti_guncelle(self):
        hesap = self.aktif_hesap
        ad = hesap.gorunen_ad if hesap else "Misafir"
        ad_etiketi = self.pencere.lblProfilAdi
        ad_etiketi.setTextFormat(Qt.PlainText)
        alan = 162 if self.pencere.width() >= 1440 else 128
        ad_etiketi.setMaximumWidth(alan)
        ad_etiketi.ensurePolished()
        ad_etiketi.setText(QFontMetrics(ad_etiketi.font()).elidedText(ad, Qt.ElideRight, alan))
        ad_etiketi.setToolTip(f"<span>{escape(ad)}</span>")
        avatar = self.pencere.lblProfilAvatar
        avatar.setTextFormat(Qt.PlainText)
        avatar.setText(ad[:1].upper())
        rol_adi = {"yonetici": "Yönetici", "kullanici": "Kullanıcı"}.get(self.aktif_rol, "Misafir oturumu")
        self.pencere.lblProfilAltBaslik.setText(rol_adi)

    def giris_ac(self):
        if self.aktif_hesap is not None:
            return
        form = HesapFormu(self.pencere, self.depolar)
        if form.exec_() == QDialog.Accepted:
            self.aktif_hesap = form.sonuc
            self.aktif_rol = form.rol
            self.profil_guncelle()
            self.oturum_degisti.emit(f"{self.aktif_rol}/{self.aktif_hesap.kimlik}")

    def duzenleme_ac(self):
        if self.aktif_hesap is None:
            return
        form = HesapFormu(self.pencere, self.depolar, rol=self.aktif_rol, aktif_hesap=self.aktif_hesap)
        if form.exec_() == QDialog.Accepted:
            self.aktif_hesap = form.sonuc
            self.profil_guncelle()

    def cikis_yap(self):
        self.aktif_hesap = None
        self.aktif_rol = None
        self.profil_guncelle()
        self.oturum_degisti.emit("misafir")
