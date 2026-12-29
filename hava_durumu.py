import json
from math import isfinite
from threading import Thread
from urllib.parse import urlencode
from urllib.request import urlopen

from PyQt5.QtCore import QObject, QTimer, pyqtSignal


KUTAHYA_HAVA_URL = "https://api.open-meteo.com/v1/forecast?" + urlencode({
    "latitude": 39.42,
    "longitude": 29.98,
    "current": "temperature_2m,weather_code",
    "timezone": "Europe/Istanbul",
})

HAVA_KODLARI = {
    0: ("☀", "Açık"),
    1: ("☀", "Az bulutlu"),
    2: ("☁", "Parçalı bulutlu"),
    3: ("☁", "Kapalı"),
    45: ("≋", "Sisli"),
    48: ("≋", "Sisli"),
    **dict.fromkeys((51, 53, 55, 56, 57), ("☂", "Çisenti")),
    **dict.fromkeys((61, 63, 65, 66, 67, 80, 81, 82), ("☂", "Yağmurlu")),
    **dict.fromkeys((71, 73, 75, 77, 85, 86), ("❄", "Karlı")),
    **dict.fromkeys((95, 96, 99), ("ϟ", "Fırtınalı")),
}


def kutahya_havasini_al():
    with urlopen(KUTAHYA_HAVA_URL, timeout=6) as yanit:
        guncel = json.load(yanit)["current"]
    sicaklik = float(guncel["temperature_2m"])
    if not isfinite(sicaklik):
        raise ValueError("Geçersiz sıcaklık.")
    simge, durum = HAVA_KODLARI.get(int(guncel["weather_code"]), ("°", "Güncel hava"))
    return f"{sicaklik:.0f} °C", simge, durum


class HavaDurumu(QObject):
    _sonuc_alindi = pyqtSignal(object)

    def __init__(self, pencere):
        super().__init__()
        self.pencere = pencere
        self.son_durum = None
        self._sonuc_alindi.connect(self.sonucu_goster)
        self.zamanlayici = QTimer(self)
        self.zamanlayici.setInterval(15 * 60 * 1000)
        self.zamanlayici.timeout.connect(self.yenile)
        self.zamanlayici.start()
        QTimer.singleShot(0, self.yenile)

    def yenile(self):
        Thread(target=self._istek_yap, daemon=True).start()

    def _istek_yap(self):
        try:
            sonuc = kutahya_havasini_al()
        except (OSError, ValueError, TypeError, KeyError):
            sonuc = None
        self._sonuc_alindi.emit(sonuc)

    def sonucu_goster(self, sonuc):
        kart = self.pencere.frmHavaDurumu
        if sonuc is not None:
            self.son_durum = sonuc
            sicaklik, simge, durum = sonuc
            self.pencere.lblHavaSimge.setText(simge)
            self.pencere.lblHavaDurumu.setText(f"{sicaklik} · {durum}")
            kart.setToolTip("Kütahya'nın güncel hava durumu. Kaynak: Open-Meteo.")
        elif self.son_durum is not None:
            sicaklik, _, _ = self.son_durum
            self.pencere.lblHavaDurumu.setText(f"{sicaklik} · Son ölçüm")
            kart.setToolTip("Hava durumu güncellenemedi. Son alınan sıcaklık gösteriliyor.")
        else:
            self.pencere.lblHavaDurumu.setText("Hava bilgisi alınamadı")
            kart.setToolTip("Servise ulaşılamadı. Uygulama yeniden deneyecek.")
