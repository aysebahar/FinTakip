from PyQt5.QtCore import Qt

from analiz_rapor import AnalizRapor
from arayuz_stili import temayi_uygula
from butce_kategoriler import ButceKategoriler
from gelirgider import GelirGider
from profil import ProfilMenusu


def sayfalari_hazirla(pencere, finans, finans_kaydet):
    gelir_gider = GelirGider(finans.islemler, finans.kategoriler, finans_kaydet)
    pencere.scrGelirGider.setWidget(gelir_gider)

    sayfalar = pencere.stkSayfalar
    butce = ButceKategoriler(finans.islemler, finans.kategoriler, finans.kategori_limitleri, finans_kaydet)
    analiz = AnalizRapor(finans.islemler)
    sayfalar.addWidget(butce)
    sayfalar.addWidget(analiz)
    pencere.finans_sayfalari = (gelir_gider, butce, analiz)
    pencere.lblUstBaslik.setTextFormat(Qt.PlainText)
    pencere.profil_menusu = ProfilMenusu(pencere)
    pencere.renkleri_guncelle()

    butce.kategoriler_degisti.connect(gelir_gider.kategorileri_guncelle)

    menu_sayfalari = {
        pencere.sayfaGostergePaneli: (pencere.btnGostergePaneli, "Merhaba"),
        pencere.sayfaGelirGiderAlani: (pencere.btnGelirGider, "Gelir/Gider Yönetimi"),
        butce: (pencere.btnButceKategoriler, "Bütçe ve Kategoriler"),
        analiz: (pencere.btnAnalizRapor, "Analiz ve Rapor"),
    }
    for sayfa, (dugme, _) in menu_sayfalari.items():
        dugme.clicked.connect(lambda _tiklandi, sayfa=sayfa: sayfalar.setCurrentWidget(sayfa))

    def aktif_menuyu_guncelle(sayfa_no):
        aktif_sayfa = sayfalar.widget(sayfa_no)
        dugme, baslik = menu_sayfalari[aktif_sayfa]
        dugme.setChecked(True)
        if aktif_sayfa is pencere.sayfaGostergePaneli:
            pencere.profil_menusu.selamlamayi_guncelle()
        else:
            pencere.lblUstBaslik.setText(baslik)
            temali_sayfa = gelir_gider if aktif_sayfa is pencere.sayfaGelirGiderAlani else aktif_sayfa
            temayi_uygula(temali_sayfa, pencere.width() >= 1440, zorla=True)
        if aktif_sayfa is butce:
            butce.yenile()

    sayfalar.currentChanged.connect(aktif_menuyu_guncelle)
    return sayfalar, gelir_gider, butce, analiz
