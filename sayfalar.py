from PyQt5.QtWidgets import QMenu

from gelirgider import GelirGider


def profil_menusunu_bagla(dugme):
    menu = QMenu(dugme)
    menu.addAction("Hesabı düzenle").setEnabled(False)
    menu.addAction("Tema ayarları").setEnabled(False)
    dugme.setMenu(menu)


def sayfalari_hazirla(pencere, islemler, kategoriler):
    gelir_gider = GelirGider(islemler, kategoriler)
    pencere.scrGelirGider.setWidget(gelir_gider)
    profil_menusunu_bagla(pencere.btnProfilMenu)
    profil_menusunu_bagla(gelir_gider.btnProfilMenu)

    sayfalar = pencere.stkSayfalar
    menu_dugmeleri = (pencere.btnGostergePaneli, pencere.btnGelirGider)

    def aktif_menuyu_guncelle(sayfa_no):
        menu_dugmeleri[sayfa_no].setChecked(True)

    sayfalar.currentChanged.connect(aktif_menuyu_guncelle)
    pencere.btnGostergePaneli.clicked.connect(
        lambda: sayfalar.setCurrentWidget(pencere.sayfaGostergePaneli)
    )
    pencere.btnGelirGider.clicked.connect(
        lambda: sayfalar.setCurrentWidget(pencere.sayfaGelirGiderAlani)
    )
    return sayfalar, gelir_gider
