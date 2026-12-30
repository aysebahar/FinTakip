import json
from math import isfinite
from threading import Thread
from urllib.parse import urlencode
from urllib.request import urlopen

from PyQt5.QtCore import QObject, QTimer, pyqtSignal
from PyQt5.QtWidgets import QDialog, QInputDialog

from arayuz_stili import fintakip_ayarlari, sorgu_formunu_temale
from kategoriler import arama_metni


SEHIRLER = (
    "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Aksaray", "Amasya", "Ankara",
    "Antalya", "Ardahan", "Artvin", "Aydın", "Balıkesir", "Bartın", "Batman",
    "Bayburt", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa",
    "Çanakkale", "Çankırı", "Çorum", "Denizli", "Diyarbakır", "Düzce", "Edirne",
    "Elazığ", "Erzincan", "Erzurum", "Eskişehir", "Gaziantep", "Giresun",
    "Gümüşhane", "Hakkâri", "Hatay", "Iğdır", "Isparta", "İstanbul", "İzmir",
    "Kahramanmaraş", "Karabük", "Karaman", "Kars", "Kastamonu", "Kayseri",
    "Kırıkkale", "Kırklareli", "Kırşehir", "Kilis", "Kocaeli", "Konya", "Kütahya",
    "Malatya", "Manisa", "Mardin", "Mersin", "Muğla", "Muş", "Nevşehir", "Niğde",
    "Ordu", "Osmaniye", "Rize", "Sakarya", "Samsun", "Siirt", "Sinop", "Sivas",
    "Şanlıurfa", "Şırnak", "Tekirdağ", "Tokat", "Trabzon", "Tunceli", "Uşak",
    "Van", "Yalova", "Yozgat", "Zonguldak",
)
VARSAYILAN_SEHIR = "Kütahya"
IL_MERKEZLERI = {"Hatay": "Antakya", "Kocaeli": "İzmit", "Sakarya": "Adapazarı"}
SEHIR_AYARI = "arayuz/hava_sehri"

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


def sehir_koordinatini_al(sehir):
    merkez = IL_MERKEZLERI.get(sehir, sehir)
    sorgu = urlencode({"name": merkez, "countryCode": "TR", "language": "tr", "count": 30})
    with urlopen(f"https://geocoding-api.open-meteo.com/v1/search?{sorgu}", timeout=6) as yanit:
        sonuclar = json.load(yanit).get("results", [])

    sehir_adi = arama_metni(sehir)
    merkez_adi = arama_metni(merkez)
    adaylar = [
        konum for konum in sonuclar
        if konum.get("country_code") == "TR"
        and arama_metni(konum.get("name", "")) == merkez_adi
    ]
    for konum in adaylar:
        if arama_metni(konum.get("admin1", "")) == sehir_adi:
            return konum["latitude"], konum["longitude"]
    for konum in adaylar:
        if konum.get("feature_code") in ("PPLA", "PPLC"):
            return konum["latitude"], konum["longitude"]
    raise ValueError("Şehrin koordinatları bulunamadı.")


def hava_verisini_al(koordinat):
    enlem, boylam = koordinat
    sorgu = urlencode({
        "latitude": enlem,
        "longitude": boylam,
        "current": "temperature_2m,weather_code",
        "timezone": "Europe/Istanbul",
    })
    with urlopen(f"https://api.open-meteo.com/v1/forecast?{sorgu}", timeout=6) as yanit:
        guncel = json.load(yanit)["current"]
    sicaklik = float(guncel["temperature_2m"])
    if not isfinite(sicaklik):
        raise ValueError("Geçersiz sıcaklık.")
    simge, durum = HAVA_KODLARI.get(int(guncel["weather_code"]), ("°", "Güncel hava"))
    return f"{sicaklik:.0f} °C", simge, durum


class HavaDurumu(QObject):
    _sonuc_alindi = pyqtSignal(int, object)

    def __init__(self, pencere):
        super().__init__()
        self.pencere = pencere
        self.ayarlar = fintakip_ayarlari()
        self.sehir = self.ayarlar.value(SEHIR_AYARI, VARSAYILAN_SEHIR, type=str)
        if self.sehir not in SEHIRLER:
            self.sehir = VARSAYILAN_SEHIR

        self.koordinatlar = {VARSAYILAN_SEHIR: (39.42, 29.98)}
        self.istek_no = 0
        self.sehir_degisimini_goster()
        pencere.btnHavaSehri.clicked.connect(self.sehir_sec)
        self._sonuc_alindi.connect(self.sonucu_goster)
        self.zamanlayici = QTimer(self)
        self.zamanlayici.setInterval(15 * 60 * 1000)
        self.zamanlayici.timeout.connect(self.yenile)
        self.zamanlayici.start()
        QTimer.singleShot(0, self.yenile)

    def sehir_sec(self):
        form = QInputDialog(self.pencere)
        form.setWindowTitle("Hava durumu şehri")
        form.setLabelText("Şehir")
        form.setComboBoxItems(SEHIRLER)
        form.setTextValue(self.sehir)
        form.setOkButtonText("Seç")
        form.setCancelButtonText("Vazgeç")
        sorgu_formunu_temale(form)
        if form.exec_() == QDialog.Accepted and form.textValue() in SEHIRLER:
            secilen = form.textValue()
            if secilen != self.sehir:
                self.sehir = secilen
                self.ayarlar.setValue(SEHIR_AYARI, self.sehir)
                self.ayarlar.sync()
                self.sehir_degisimini_goster()
                self.yenile()

    def sehir_degisimini_goster(self):
        self.son_durum = None
        self.pencere.btnHavaSehri.setText(f"{self.sehir} ▾")
        self.pencere.btnHavaSehri.setAccessibleName(f"Hava durumu şehri, {self.sehir}. Şehir seç.")
        self.pencere.lblHavaSimge.setText("°")
        self.pencere.lblHavaDurumu.setText("Hava durumu alınıyor")
        self.pencere.frmHavaDurumu.setToolTip(f"{self.sehir} için hava durumu alınıyor.")

    def yenile(self):
        self.istek_no += 1
        Thread(
            target=self._istek_yap,
            args=(self.istek_no, self.sehir, self.koordinatlar.get(self.sehir)),
            daemon=True,
        ).start()

    def _istek_yap(self, istek_no, sehir, koordinat):
        try:
            if koordinat is None:
                koordinat = sehir_koordinatini_al(sehir)
            sonuc = koordinat, hava_verisini_al(koordinat)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            sonuc = None
        self._sonuc_alindi.emit(istek_no, sonuc)

    def sonucu_goster(self, istek_no, sonuc):
        if istek_no != self.istek_no:
            return
        kart = self.pencere.frmHavaDurumu
        if sonuc is not None:
            koordinat, self.son_durum = sonuc
            self.koordinatlar[self.sehir] = koordinat
            sicaklik, simge, durum = self.son_durum
            self.pencere.lblHavaSimge.setText(simge)
            self.pencere.lblHavaDurumu.setText(f"{sicaklik} · {durum}")
            kart.setToolTip(f"{self.sehir} için güncel hava durumu. Kaynak: Open-Meteo.")
        elif self.son_durum is not None:
            sicaklik, _, _ = self.son_durum
            self.pencere.lblHavaDurumu.setText(f"{sicaklik} · Son ölçüm")
            kart.setToolTip("Hava durumu güncellenemedi. Son alınan sıcaklık gösteriliyor.")
        else:
            self.pencere.lblHavaDurumu.setText("Hava bilgisi alınamadı")
            kart.setToolTip("Servise ulaşılamadı. Uygulama yeniden deneyecek.")
