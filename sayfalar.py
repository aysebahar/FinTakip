from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QMenu, QScrollArea, QSizePolicy, QStackedWidget, QToolButton

from gelirgider import GelirGider


def profil_menusunu_bagla(kart, yerlesim):
    # Şeffaf düğme, profil kartının tamamını tıklanabilir yapar.
    dugme = QToolButton(kart)
    dugme.setObjectName("btnProfilMenu")
    dugme.setAccessibleName("Profil menüsü")
    dugme.setFocusPolicy(Qt.StrongFocus)
    dugme.setCursor(Qt.PointingHandCursor)
    dugme.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    dugme.setPopupMode(QToolButton.InstantPopup)
    yerlesim.addWidget(dugme, 0, 0)

    menu = QMenu(dugme)
    menu.addAction("Hesabı düzenle").setEnabled(False)
    menu.addAction("Tema ayarları").setEnabled(False)
    dugme.setMenu(menu)


def sayfalari_hazirla(pencere, islemler, kategoriler):
    panel_alani = pencere.scrPanelIcerik
    gelir_gider = GelirGider(islemler, kategoriler)
    profil_menusunu_bagla(pencere.frmPanelProfil, pencere.lytProfilKart)
    profil_menusunu_bagla(gelir_gider.frmPanelProfil, gelir_gider.lytProfilKart_2)

    gelir_gider_alani = QScrollArea()
    gelir_gider_alani.setFrameShape(QFrame.NoFrame)
    gelir_gider_alani.setWidgetResizable(True)
    gelir_gider_alani.setWidget(gelir_gider)

    # Profil kartları yatayda kaymasın diye iki tarafta da aynı payı ayır.
    for alan in (panel_alani, gelir_gider_alani):
        alan.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)

    sayfalar = QStackedWidget()
    sayfalar.addWidget(panel_alani)
    sayfalar.addWidget(gelir_gider_alani)
    pencere.horizontalLayout.addWidget(sayfalar, 1)

    menu_dugmeleri = (pencere.btnGostergePaneli, pencere.btnGelirGider)
    for dugme in menu_dugmeleri:
        dugme.setCheckable(True)
        dugme.setAutoExclusive(True)

    def aktif_menuyu_guncelle(sayfa_no):
        menu_dugmeleri[sayfa_no].setChecked(True)

    sayfalar.currentChanged.connect(aktif_menuyu_guncelle)
    aktif_menuyu_guncelle(sayfalar.currentIndex())

    pencere.btnGostergePaneli.clicked.connect(lambda: sayfalar.setCurrentIndex(0))
    pencere.btnGelirGider.clicked.connect(lambda: sayfalar.setCurrentIndex(1))
    return sayfalar, gelir_gider
