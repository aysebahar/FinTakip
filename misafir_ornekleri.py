from decimal import Decimal

from PyQt5.QtCore import QDate

from hatirlaticilar import HatirlaticiKaydi


def misafir_orneklerini_ekle(finans, bugun):
    ay_basi = QDate(bugun.year(), bugun.month(), 1)
    market = "Market (örnek)"
    ulasim = "Ulaşım (örnek)"
    yurt = "Yurt (örnek)"
    fatura = "Faturalar (örnek)"

    def islem(tarih, aciklama, kategori, tur, tutar, yildizli=False):
        kayit = (tarih.toString("dd.MM.yyyy"), f"Örnek · {aciklama}", kategori, tur, Decimal(tutar))
        finans.islemler.append((*kayit, True) if yildizli else kayit)
        finans.kategoriler.setdefault(kategori, set()).add(tur)

    onceki_aylar = (
        (3, "11250", "4100", "1280.50", "420"),
        (2, "12750", "4300", "1465.75", "510"),
        (1, "12100", "4500", "1520", "560"),
    )
    for fark, gelir, yurt_tutari, market_tutari, ulasim_tutari in onceki_aylar:
        ay = ay_basi.addMonths(-fark)
        islem(ay.addDays(4), "Staj ücreti", "Maaş", "gelir", gelir)
        islem(ay.addDays(6), "Yurt ödemesi", yurt, "gider", yurt_tutari)
        islem(ay.addDays(14), "Aylık market alışverişi", market, "gider", market_tutari)
        islem(ay.addDays(20), "Şehir içi ulaşım", ulasim, "gider", ulasim_tutari)

    bu_ay = (
        (3, "Burs ödemesi", "Burs", "gelir", "4250", True),
        (6, "Yurt ödemesi", yurt, "gider", "4800", False),
        (8, "Market alışverişi", market, "gider", "920", False),
        (11, "Otobüs kartı yüklemesi", ulasim, "gider", "550", False),
        (14, "Staj ücreti", "Maaş", "gelir", "10800", False),
        (17, "Haftalık market alışverişi", market, "gider", "780", False),
        (20, "Yemek", "Yemek", "gider", "325.50", False),
        (23, "Tren bileti", ulasim, "gider", "350", True),
        (25, "İnternet faturası", fatura, "gider", "280.50", False),
        (28, "Kırtasiye alışverişi", "Eğitim (örnek)", "gider", "215.75", False),
    )
    for gun, *kayit in bu_ay:
        islem(ay_basi.addDays(min(gun, bugun.day()) - 1), *kayit)

    for kategori, limit in ((market, "2000"), (ulasim, "900"), (yurt, "6000")):
        finans.kategori_limitleri.setdefault((bugun.year(), bugun.month(), kategori), Decimal(limit))
    onceki_ay = bugun.addMonths(-1)
    finans.kategori_limitleri.setdefault((onceki_ay.year(), onceki_ay.month(), fatura), Decimal("750"))
    finans.aylik_limitler.setdefault(bugun.toString("yyyy-MM"), 1_050_000)

    internet_tarihi = ay_basi.addDays(min(25, bugun.day()) - 1)
    yurt_tarihi = bugun.addDays(1)
    finans.hatirlaticilar.extend((
        HatirlaticiKaydi("Örnek · İnternet faturası", internet_tarihi, "Yeşil", fatura, True),
        HatirlaticiKaydi("Örnek · Yurt ücreti", yurt_tarihi, "Mor", yurt, tekrar_gunu=yurt_tarihi.day()),
        HatirlaticiKaydi("Örnek · Telefon faturası", bugun.addDays(-2), "Turuncu", fatura),
    ))
