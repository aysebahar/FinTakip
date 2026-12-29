from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sqlite3

from PyQt5.QtCore import QDate, Qt

from arayuz_stili import fintakip_ayarlari
from hatirlaticilar import RENKLER, HatirlaticiKaydi
from islemler import ORNEK_ISLEMLER
from kategoriler import kategorileri_hazirla
from misafir_ornekleri import misafir_orneklerini_ekle


class FinansKayitHatasi(Exception):
    pass


@dataclass
class FinansVerisi:
    islemler: list = field(default_factory=list)
    kategoriler: dict = field(default_factory=kategorileri_hazirla)
    kategori_limitleri: dict = field(default_factory=dict)
    hatirlaticilar: list = field(default_factory=list)
    aylik_limitler: dict = field(default_factory=dict)
    misafir_ornekleri_yuklendi: bool = False

    def uygula(self, kaynak):
        # Açık ekranlar aynı listeleri ve sözlükleri kullanmaya devam eder.
        self.islemler[:] = kaynak.islemler
        self.hatirlaticilar[:] = kaynak.hatirlaticilar
        self.kategoriler.clear()
        self.kategoriler.update({ad: turler.copy() for ad, turler in kaynak.kategoriler.items()})
        self.kategori_limitleri.clear()
        self.kategori_limitleri.update(kaynak.kategori_limitleri)
        self.aylik_limitler.clear()
        self.aylik_limitler.update(kaynak.aylik_limitler)
        self.misafir_ornekleri_yuklendi = kaynak.misafir_ornekleri_yuklendi

    def kayda_donustur(self):
        return json.dumps({
            "islemler": [(*islem[:4], str(islem[4]), *islem[5:]) for islem in self.islemler],
            "kategoriler": {ad: sorted(turler) for ad, turler in self.kategoriler.items()},
            "kategori_limitleri": [
                (yil, ay, kategori, str(limit))
                for (yil, ay, kategori), limit in self.kategori_limitleri.items()
            ],
            "hatirlaticilar": [
                (kayit.baslik, kayit.tarih.toString(Qt.ISODate), kayit.renk, kayit.kategori, kayit.odendi)
                for kayit in self.hatirlaticilar
            ],
            "aylik_limitler": self.aylik_limitler,
            "misafir_ornekleri_yuklendi": self.misafir_ornekleri_yuklendi,
        }, ensure_ascii=False)

    @classmethod
    def kayittan_olustur(cls, icerik):
        def tutar(deger):
            sayi = Decimal(deger)
            if not sayi.is_finite() or sayi <= 0:
                raise ValueError
            return sayi

        try:
            kayit = json.loads(icerik)
            islemler = [
                (tarih, aciklama, kategori, tur, tutar(deger), *yildiz)
                for tarih, aciklama, kategori, tur, deger, *yildiz in kayit["islemler"]
            ]
            kategoriler = {ad: set(turler) for ad, turler in kayit["kategoriler"].items()}
            kategori_limitleri = {
                (yil, ay, kategori): tutar(limit)
                for yil, ay, kategori, limit in kayit["kategori_limitleri"]
            }
            hatirlaticilar = [
                HatirlaticiKaydi(baslik, QDate.fromString(tarih, Qt.ISODate), renk, kategori, odendi)
                for baslik, tarih, renk, kategori, odendi in kayit["hatirlaticilar"]
            ]
            if any(not kayit.tarih.isValid() or kayit.renk not in RENKLER for kayit in hatirlaticilar):
                raise ValueError
            aylik_limitler = {ay: int(limit) for ay, limit in kayit["aylik_limitler"].items()}
            misafir_ornekleri_yuklendi = kayit.get("misafir_ornekleri_yuklendi", False) is True
        except (AttributeError, KeyError, TypeError, ValueError, InvalidOperation):
            raise FinansKayitHatasi("Finans kayıtları okunamadı. Kayıt dosyasına dokunulmadı.") from None
        return cls(islemler, kategoriler, kategori_limitleri, hatirlaticilar, aylik_limitler, misafir_ornekleri_yuklendi)


class FinansDeposu:
    def __init__(self):
        ayarlar = fintakip_ayarlari()
        ayarlar.setFallbacksEnabled(False)
        self.veritabani = Path(ayarlar.fileName()).with_name("finans.sqlite3")
        self.ayarlar = ayarlar

    @contextmanager
    def baglan(self):
        try:
            self.veritabani.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.veritabani, timeout=1)) as baglanti, baglanti:
                baglanti.execute("""
                    CREATE TABLE IF NOT EXISTS finans_kayitlari (
                        profil TEXT PRIMARY KEY, surum INTEGER NOT NULL, icerik TEXT NOT NULL
                    )
                """)
                yield baglanti
        except (OSError, sqlite3.Error):
            raise FinansKayitHatasi("Finans veritabanına erişilemedi. Yeniden dene.") from None

    def oku(self, profil):
        with self.baglan() as baglanti:
            satir = baglanti.execute(
                "SELECT surum, icerik FROM finans_kayitlari WHERE profil = ?", (profil,)
            ).fetchone()
        if satir is not None:
            surum, icerik = satir
            return FinansVerisi.kayittan_olustur(icerik), surum
        if profil != "misafir":
            return FinansVerisi(), 0

        # Önceki genel limitlerin hesap sahibi bilinmiyor. Misafir alanında koru.
        self.ayarlar.beginGroup("aylik_harcama_limitleri")
        aylik_limitler = {}
        try:
            for ay in self.ayarlar.childKeys():
                try:
                    limit = int(self.ayarlar.value(ay, "0", type=str))
                except ValueError:
                    continue
                if limit > 0:
                    aylik_limitler[ay] = limit
        finally:
            self.ayarlar.endGroup()
        return FinansVerisi(list(ORNEK_ISLEMLER), kategorileri_hazirla(ORNEK_ISLEMLER), aylik_limitler=aylik_limitler), 0

    def oturumu_ac(self, profil):
        for _ in range(3):
            finans, surum = self.oku(profil)
            if profil != "misafir" or finans.misafir_ornekleri_yuklendi:
                return finans, surum

            misafir_orneklerini_ekle(finans, QDate.currentDate())
            finans.misafir_ornekleri_yuklendi = True
            yeni_surum = self.kaydet(profil, surum, finans)
            if yeni_surum is not None:
                return finans, yeni_surum
        raise FinansKayitHatasi("Misafir kayıtları başka bir pencerede değişti. Yeniden dene.")

    def kaydet(self, profil, surum, finans):
        icerik = finans.kayda_donustur()
        with self.baglan() as baglanti:
            if surum == 0:
                sonuc = baglanti.execute(
                    "INSERT INTO finans_kayitlari VALUES (?, 1, ?) ON CONFLICT(profil) DO NOTHING",
                    (profil, icerik),
                )
            else:
                sonuc = baglanti.execute(
                    "UPDATE finans_kayitlari SET surum = surum + 1, icerik = ? WHERE profil = ? AND surum = ?",
                    (icerik, profil, surum),
                )
            return surum + 1 if sonuc.rowcount == 1 else None
