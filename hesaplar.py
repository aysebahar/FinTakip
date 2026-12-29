from dataclasses import dataclass, replace
import hashlib
import hmac
import json
from pathlib import Path
import re
from secrets import token_bytes
from uuid import NAMESPACE_OID, UUID, uuid4, uuid5

from PyQt5.QtCore import QLockFile, QSettings

from arayuz_stili import fintakip_ayarlari


HESAP_ANAHTARI = "yonetici/hesap"
HESAP_ANAHTARLARI = {"kullanici": "kullanici/hesap", "yonetici": HESAP_ANAHTARI}
EN_AZ_PAROLA_UZUNLUGU = 8


def parola_ozeti(parola, tuz):
    return hashlib.scrypt(
        parola.encode("utf-8"), salt=tuz, n=2**15, r=8, p=3, maxmem=64 * 1024**2, dklen=32,
    )


@dataclass(frozen=True)
class YerelHesap:
    kullanici_adi: str
    gorunen_ad: str
    tuz: bytes
    ozet: bytes
    kimlik: str

    @classmethod
    def olustur(cls, kullanici_adi, gorunen_ad, parola, *, kimlik=None):
        tuz = token_bytes(16)
        return cls(kullanici_adi, gorunen_ad, tuz, parola_ozeti(parola, tuz), kimlik or uuid4().hex)

    def parola_dogru_mu(self, parola):
        return hmac.compare_digest(self.ozet, parola_ozeti(parola, self.tuz))

    def guncelle(self, kullanici_adi, gorunen_ad, yeni_parola):
        if yeni_parola:
            return self.olustur(kullanici_adi, gorunen_ad, yeni_parola, kimlik=self.kimlik)
        return replace(self, kullanici_adi=kullanici_adi, gorunen_ad=gorunen_ad)

    @classmethod
    def kayittan_olustur(cls, kayit):
        tuz = bytes.fromhex(kayit["tuz"])
        # Önceki hesaplar, ilk girişte ve yeniden açıldığında aynı kimliği alır.
        kimlik = UUID(kayit["kimlik"]).hex if "kimlik" in kayit else uuid5(NAMESPACE_OID, f"FinTakip/{tuz.hex()}").hex
        hesap = cls(
            kayit["kullanici_adi"], kayit["gorunen_ad"],
            tuz, bytes.fromhex(kayit["ozet"]), kimlik,
        )
        if not isinstance(hesap.gorunen_ad, str) or not isinstance(hesap.kullanici_adi, str):
            raise ValueError
        if len(hesap.tuz) != 16 or len(hesap.ozet) != 32:
            raise ValueError
        return hesap

    def kayda_donustur(self):
        return {
            "kullanici_adi": self.kullanici_adi,
            "gorunen_ad": self.gorunen_ad,
            "tuz": self.tuz.hex(),
            "ozet": self.ozet.hex(),
            "kimlik": self.kimlik,
        }


class HesapDeposu:
    def __init__(self, rol="yonetici"):
        self.anahtar = HESAP_ANAHTARLARI[rol]
        self.yonetici = rol == "yonetici"
        self.ayarlar = fintakip_ayarlari()
        self.ayarlar.setFallbacksEnabled(False)

    def kayit_var_mi(self):
        self.ayarlar.sync()
        return self.ayarlar.contains(self.anahtar)

    def oku(self, kullanici_adi):
        return self.hesaplari_oku().get(kullanici_adi.casefold())

    def hesaplari_oku(self):
        self.ayarlar.sync()
        if self.ayarlar.status() != QSettings.NoError:
            raise ValueError("Hesap bilgileri okunamadı.")
        if not self.ayarlar.contains(self.anahtar):
            return {}

        try:
            kayit = json.loads(self.ayarlar.value(self.anahtar, type=str))
            if kayit["surum"] == 1:
                # İlk sürümde rol başına tek bir hesap kaydediliyordu.
                hesaplar = [YerelHesap.kayittan_olustur(kayit)]
            elif kayit["surum"] == 2 and not self.yonetici:
                hesap_kayitlari = kayit["hesaplar"]
                if not isinstance(hesap_kayitlari, list):
                    raise ValueError
                hesaplar = [YerelHesap.kayittan_olustur(veri) for veri in hesap_kayitlari]
            else:
                raise ValueError
            kullanicilar = {hesap.kullanici_adi.casefold(): hesap for hesap in hesaplar}
            if len(kullanicilar) != len(hesaplar):
                raise ValueError
        except (AttributeError, KeyError, TypeError, ValueError):
            raise ValueError("Hesap kaydının biçimi geçersiz.") from None
        return kullanicilar

    def kaydet(self, hesap, onceki_hesap):
        ayar_yolu = Path(self.ayarlar.fileName())
        try:
            ayar_yolu.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            raise ValueError("Hesap kaydedilemedi.") from None
        kilit = QLockFile(str(ayar_yolu.with_suffix(".yonetici.lock")))
        if not kilit.tryLock(300):
            raise ValueError("Hesap başka bir pencerede kullanılıyor. Yeniden dene.")

        try:
            kullanicilar = self.hesaplari_oku()
            if onceki_hesap is not None:
                eski_ad = onceki_hesap.kullanici_adi.casefold()
                if kullanicilar.get(eski_ad) != onceki_hesap:
                    raise ValueError("Hesap bilgileri başka bir pencerede değişti. Yeniden giriş yap.")
                del kullanicilar[eski_ad]
            elif self.yonetici and kullanicilar:
                raise ValueError("Yönetici hesabı zaten kurulu. Yönetici girişi yap.")

            yeni_ad = hesap.kullanici_adi.casefold()
            if yeni_ad in kullanicilar:
                raise ValueError("Bu kullanıcı adı zaten kullanılıyor.")
            kullanicilar[yeni_ad] = hesap
            if self.yonetici:
                kayit = {"surum": 1, **hesap.kayda_donustur()}
            else:
                kayit = {"surum": 2, "hesaplar": [deger.kayda_donustur() for deger in kullanicilar.values()]}
            self.ayarlar.setValue(self.anahtar, json.dumps(kayit, ensure_ascii=False))
            self.ayarlar.sync()
            if self.ayarlar.status() != QSettings.NoError:
                raise ValueError("Hesap kaydedilemedi.")
        finally:
            kilit.unlock()


def hesap_alanlarini_dogrula(kullanici_adi, gorunen_ad):
    if not gorunen_ad or len(gorunen_ad) > 60:
        raise ValueError("Profilde görünecek adı gir. Ad en fazla 60 karakter olabilir.")
    if not re.fullmatch(r"[\w.-]{3,40}", kullanici_adi):
        raise ValueError("Kullanıcı adı 3–40 karakter olmalı. Harf, rakam, nokta, tire ve alt çizgi kullanabilirsin.")


def yeni_parolayi_dogrula(parola, tekrar):
    if len(parola) < EN_AZ_PAROLA_UZUNLUGU or len(parola.encode("utf-8")) > 1024:
        raise ValueError(f"En az {EN_AZ_PAROLA_UZUNLUGU} karakterden oluşan bir parola gir.")
    if parola != tekrar:
        raise ValueError("Yeni parola ve tekrarı eşleşmiyor.")
