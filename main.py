import sys
from pathlib import Path

import PyQt5
from PyQt5.QtCore import QCoreApplication
from PyQt5.QtWidgets import QApplication

from gosterge_paneli import pencereyi_hazirla, yenile
from islemler import ORNEK_ISLEMLER, islem_dugmelerini_bagla
from kategoriler import kategorileri_hazirla
from sayfalar import sayfalari_hazirla

if __name__ == "__main__":
    if sys.platform == "win32":
        # Qt'ye PyQt5 eklentilerinin klasörünü göster.
        eklenti_klasoru = Path(PyQt5.__file__).parent / "Qt5" / "plugins"
        QCoreApplication.addLibraryPath(str(eklenti_klasoru))

    uygulama = QApplication(sys.argv)
    pencere = pencereyi_hazirla()
    islemler = list(ORNEK_ISLEMLER)
    kategoriler = kategorileri_hazirla(islemler)
    sayfalar, gelir_gider, butce, analiz = sayfalari_hazirla(pencere, islemler, kategoriler)

    def ekranlari_yenile():
        yenile(pencere, islemler)
        gelir_gider.tabloyu_doldur()
        butce.yenile()
        analiz.yenile()

    def paneli_yenile():
        sayfalar.setCurrentWidget(pencere.sayfaGostergePaneli)
        yenile(pencere, islemler)
        pencere.statusBar().showMessage("Gösterge paneli yenilendi.", 2500)

    pencere.btnFinTakip.clicked.connect(paneli_yenile)
    islem_dugmelerini_bagla(pencere, gelir_gider, islemler, kategoriler, ekranlari_yenile)
    ekranlari_yenile()

    pencere.show()
    sys.exit(uygulama.exec_())
