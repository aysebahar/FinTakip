from PyQt5.QtWidgets import QMenu

from analiz_rapor import AnalizRapor
from butce_kategoriler import ButceKategoriler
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
    butce = ButceKategoriler(islemler, kategoriler)
    analiz = AnalizRapor(islemler)
    sayfalar.addWidget(butce)
    sayfalar.addWidget(analiz)

    butce.kategoriler_degisti.connect(gelir_gider.kategorileri_guncelle)

    menu_dugmeleri = {
        pencere.sayfaGostergePaneli: pencere.btnGostergePaneli,
        pencere.sayfaGelirGiderAlani: pencere.btnGelirGider,
        butce: pencere.btnButceKategoriler,
        analiz: pencere.btnAnalizRapor,
    }
    for sayfa, dugme in menu_dugmeleri.items():
        dugme.clicked.connect(lambda _tiklandi, sayfa=sayfa: sayfalar.setCurrentWidget(sayfa))

    def aktif_menuyu_guncelle(sayfa_no):
        aktif_sayfa = sayfalar.widget(sayfa_no)
        menu_dugmeleri[aktif_sayfa].setChecked(True)
        if aktif_sayfa is butce:
            butce.yenile()

    sayfalar.currentChanged.connect(aktif_menuyu_guncelle)
    return sayfalar, gelir_gider, butce, analiz
