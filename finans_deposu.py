from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from PyQt5.QtCore import QDate, Qt

from arayuz_stili import fintakip_ayarlari
from hatirlaticilar import RENKLER, HatirlaticiKaydi, aylik_hatirlaticilari_ilerlet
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
        return {
            "islemler": [(*islem[:4], str(islem[4]), *islem[5:]) for islem in self.islemler],
            "kategoriler": [(ad, sorted(turler)) for ad, turler in self.kategoriler.items()],
            "kategori_limitleri": [
                (yil, ay, kategori, str(limit))
                for (yil, ay, kategori), limit in self.kategori_limitleri.items()
            ],
            "hatirlaticilar": [
                (
                    kayit.baslik, kayit.tarih.toString(Qt.ISODate), kayit.renk,
                    kayit.kategori, kayit.odendi, kayit.tekrar_gunu,
                )
                for kayit in self.hatirlaticilar
            ],
            "aylik_limitler": self.aylik_limitler.copy(),
            "misafir_ornekleri_yuklendi": self.misafir_ornekleri_yuklendi,
        }

    @classmethod
    def kayittan_olustur(cls, kayit):
        def tutar(deger):
            sayi = Decimal(deger)
            if not sayi.is_finite() or sayi <= 0:
                raise ValueError
            return sayi

        try:
            islemler = [
                (tarih, aciklama, kategori, tur, tutar(deger), *yildiz)
                for tarih, aciklama, kategori, tur, deger, *yildiz in kayit["islemler"]
            ]
            kategoriler = {ad: set(turler) for ad, turler in kayit["kategoriler"]}
            kategori_limitleri = {
                (yil, ay, kategori): tutar(limit)
                for yil, ay, kategori, limit in kayit["kategori_limitleri"]
            }
            hatirlaticilar = [
                HatirlaticiKaydi(baslik, QDate.fromString(tarih, Qt.ISODate), renk, kategori, odendi, *tekrar)
                for baslik, tarih, renk, kategori, odendi, *tekrar in kayit["hatirlaticilar"]
            ]
            if any(
                not hatirlatici.tarih.isValid()
                or hatirlatici.renk not in RENKLER
                or type(hatirlatici.tekrar_gunu) is not int
                or not 0 <= hatirlatici.tekrar_gunu <= 31
                for hatirlatici in hatirlaticilar
            ):
                raise ValueError
            aylik_limitler = {ay: int(limit) for ay, limit in kayit["aylik_limitler"].items()}
            misafir_ornekleri_yuklendi = kayit.get("misafir_ornekleri_yuklendi", False) is True
        except (AttributeError, KeyError, TypeError, ValueError, InvalidOperation):
            raise FinansKayitHatasi("Finans kayıtları okunamadı.") from None
        return cls(islemler, kategoriler, kategori_limitleri, hatirlaticilar, aylik_limitler, misafir_ornekleri_yuklendi)


class FinansDeposu:
    def __init__(self):
        self.istemci = MongoClient(
            "mongodb://127.0.0.1:27017",
            serverSelectionTimeoutMS=3000,
            timeoutMS=5000,
        )
        self.koleksiyon = self.istemci["fintakip"]["finans_kayitlari"]
        self.ayarlar = fintakip_ayarlari()
        self.ayarlar.setFallbacksEnabled(False)

    def oku(self, profil):
        try:
            kayit = self.koleksiyon.find_one({"_id": profil})
        except PyMongoError as hata:
            raise FinansKayitHatasi(
                "MongoDB’den finans kayıtları okunamadı. MongoDB servisinin çalıştığını kontrol et."
            ) from hata

        if kayit is not None:
            surum = kayit.get("surum")
            if isinstance(surum, bool) or not isinstance(surum, int) or surum < 1:
                raise FinansKayitHatasi("MongoDB’deki finans kaydının sürümü geçersiz.")
            return FinansVerisi.kayittan_olustur(kayit.get("icerik")), surum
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
        return FinansVerisi(aylik_limitler=aylik_limitler), 0

    def oturumu_ac(self, profil):
        for _ in range(3):
            finans, surum = self.oku(profil)
            bugun = QDate.currentDate()
            ornek_eklenecek = profil == "misafir" and not finans.misafir_ornekleri_yuklendi
            if ornek_eklenecek:
                misafir_orneklerini_ekle(finans, bugun)
                finans.misafir_ornekleri_yuklendi = True

            tekrar_eklendi = aylik_hatirlaticilari_ilerlet(finans.hatirlaticilar, bugun)
            if not (ornek_eklenecek or tekrar_eklendi):
                return finans, surum
            yeni_surum = self.kaydet(profil, surum, finans)
            if yeni_surum is not None:
                return finans, yeni_surum
        raise FinansKayitHatasi("Finans kayıtları başka bir pencerede değişti. Yeniden dene.")

    def kaydet(self, profil, surum, finans):
        icerik = finans.kayda_donustur()
        try:
            if surum == 0:
                self.koleksiyon.insert_one({"_id": profil, "surum": 1, "icerik": icerik})
                return 1
            sonuc = self.koleksiyon.update_one(
                {"_id": profil, "surum": surum},
                {"$set": {"icerik": icerik}, "$inc": {"surum": 1}},
            )
            return surum + 1 if sonuc.matched_count == 1 else None
        except DuplicateKeyError:
            return None
        except PyMongoError as hata:
            raise FinansKayitHatasi("Finans kayıtları MongoDB’ye yazılamadı. Bağlantıyı kontrol et.") from hata
