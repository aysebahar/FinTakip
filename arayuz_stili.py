from pathlib import Path
import re

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import QApplication, QDialogButtonBox, QMessageBox


ARAYUZ_KLASORU = Path(__file__).resolve().with_name("ui")
ORTAK_STIL = (ARAYUZ_KLASORU / "fintakip.qss").read_text(encoding="utf-8")

OLCEKLER = {
    False: {"METIN": 13, "KUCUK": 11, "BOLUM": 16, "VURGU": 26, "ALAN": 21},
    True: {"METIN": 15, "KUCUK": 12, "BOLUM": 19, "VURGU": 32, "ALAN": 25},
}

TEMA_ADLARI = {"ana": "Ana tema", "aydinlik": "Aydınlık", "koyu": "Koyu"}

PALETLER = {
    "aydinlik": {
        "zemin": "#F4F6FA", "kart": "#FFFFFF", "alan": "#F5F7FB", "katman": "#EBF0F8",
        "cizgi": "#DFE5F0", "odak": "#768DBF", "metin": "#202943", "ikincil": "#52617D",
        "vurgu_metin": "#3C5388", "soluk": "#626F87", "acik": "#FFFFFF", "secim": "#DDE7FA",
        "birincil": "#4B6299", "birincil_acik": "#576DA5", "dolgulu": "#6680BA",
        "menu": "#EAF0FA", "menu_secim": "#D5E2FA", "menu_hover": "#DDE7F8", "menu_yazi": "#243450",
        "gelir": "#1C6551", "gider": "#99364A", "gelir_zemin": "#E3F1EC", "gider_zemin": "#EEF1FA",
        "tehlike_zemin": "#FFF0F2", "tehlike_cizgi": "#E6BBC5", "tehlike_dolgu": "#AD4359",
        "uyari": "#9A681C", "yildiz_zemin": "#FFF3CC",
    },
    "koyu": {
        "zemin": "#181624", "kart": "#242233", "alan": "#2C283C", "katman": "#322C43",
        "cizgi": "#433C54", "odak": "#AE93D5", "metin": "#F2EDF8", "ikincil": "#CCBFDA",
        "vurgu_metin": "#E5D4F8", "soluk": "#B9ACC8", "acik": "#FFFFFF", "secim": "#4E416A",
        "birincil": "#604A80", "birincil_acik": "#73568F", "dolgulu": "#B68CDC",
        "menu": "#14121D", "menu_secim": "#413355", "menu_hover": "#332943", "menu_yazi": "#F0E8F8",
        "gelir": "#93DABD", "gider": "#FFA6B4", "gelir_zemin": "#264238", "gider_zemin": "#433653",
        "tehlike_zemin": "#482D3E", "tehlike_cizgi": "#86586C", "tehlike_dolgu": "#D66D81",
        "uyari": "#E3B16A", "yildiz_zemin": "#46391F",
    },
}

# Tasarımcıdaki ana tema renkleri, yazı ve yüzey rollerine göre yeniden kullanılır.
YAZI_ROLLERI = {
    **dict.fromkeys(("#382B36", "#382835", "#402539", "#352532", "#4F3448"), "metin"),
    **dict.fromkeys(("#624B5C", "#6C5264", "#684D60", "#553E50"), "ikincil"),
    **dict.fromkeys(("#654559", "#50354B", "#68415D", "#68485E", "#5E3553", "#64455B", "#6C3D5F", "#714663"), "vurgu_metin"),
    **dict.fromkeys(("#80727D", "#796675"), "soluk"),
    **dict.fromkeys(("#FFFFFF", "#FBEBF3"), "acik"),
    "#246348": "gelir",
    **dict.fromkeys(("#943B54", "#93354A", "#A63248"), "gider"),
    "#956300": "uyari",
    "#EDE4EA": "cizgi",
}
DOLGU_ROLLERI = {
    "#F7F4F7": "zemin",
    "#FFFFFF": "kart",
    **dict.fromkeys(("#FAF7F9", "#FAF6F8"), "alan"),
    **dict.fromkeys(("#F5EEF3", "#F4ECF2", "#F3E8EF", "#F2E7EE", "#F2ECF0", "#F8EFF5", "#F7E8F1", "#FAEFF4"), "katman"),
    **dict.fromkeys(("#F0D6E4", "#F0DCE9", "#F2DFEA", "#F4E2EC", "#F0DBE8", "#F3E3ED", "#EEDFE9", "#E5CCDC", "#E8CAE0"), "secim"),
    **dict.fromkeys(("#66445F", "#67445E", "#68445E"), "birincil"),
    **dict.fromkeys(("#824F70", "#7A5170"), "birincil_acik"),
    **dict.fromkeys(("#AD668B", "#A7658B"), "dolgulu"),
    **dict.fromkeys(("#FFF3F5", "#FBE1E7"), "tehlike_zemin"),
    "#A63248": "tehlike_dolgu", "#AD761F": "uyari", "#FFF4D0": "yildiz_zemin",
    "#E2F0E9": "gelir_zemin", "#F1E2EC": "gider_zemin",
}
KENAR_ROLLERI = {
    **dict.fromkeys(("#E6DCE4", "#E9DCE5", "#E4D7E0", "#E1D3DC", "#EAD8E1", "#EDE4EA"), "cizgi"),
    **dict.fromkeys(("#AD7897", "#A87393", "#B481A0", "#C8A7BC", "#A8799D", "#EBC968"), "odak"),
    **dict.fromkeys(("#68445E", "#7A5170"), "birincil"),
    **dict.fromkeys(("#EAC5CD", "#C98090", "#A63248"), "tehlike_cizgi"),
    "#D6A83A": "uyari",
}
MENU_ROLLERI = {
    **dict.fromkeys(("#F7E4ED", "#E7DBE4", "#FFFFFF"), "menu_yazi"),
    "#2D1E2B": "menu", "#50354B": "menu_secim",
    **dict.fromkeys(("#51384D", "#4A3044"), "menu_hover"),
    **dict.fromkeys(("#684D61", "#704C66"), "cizgi"),
    **dict.fromkeys(("#E8A8C6", "#F7BBD5", "#DDA9C5"), "odak"),
}
CSS_OZELLIK = re.compile(r"(?<=[{;])(\s*)([-a-z]+)(\s*:\s*)([^;{}]+)")
CSS_RENK = re.compile(r"#[0-9a-fA-F]{6}\b")


def etkin_tema():
    uygulama = QApplication.instance()
    if uygulama is None:
        return "ana"
    return uygulama.property("finTakipTemasi") or "ana"


def tema_rengi(renk, ozellik="color", menu=False):
    palet = PALETLER.get(etkin_tema())
    if palet is None:
        return renk
    kod = renk.upper()
    if menu and kod in MENU_ROLLERI:
        return palet[MENU_ROLLERI[kod]]
    if ozellik.startswith("border"):
        roller = KENAR_ROLLERI
    elif ozellik in ("color", "selection-color"):
        roller = YAZI_ROLLERI
    else:
        roller = DOLGU_ROLLERI
    return palet.get(roller.get(kod), renk)


def stili_renklendir(stil, menu=False):
    if etkin_tema() == "ana":
        return stil

    def degerleri_duzenle(eslesme):
        bosluk, ozellik, ayrac, deger = eslesme.groups()
        deger = CSS_RENK.sub(lambda renk: tema_rengi(renk.group(), ozellik, menu), deger)
        return bosluk + ozellik + ayrac + deger

    return CSS_OZELLIK.sub(degerleri_duzenle, stil)


def fintakip_ayarlari():
    return QSettings(QSettings.IniFormat, QSettings.UserScope, "FinTakip", "FinTakip")


def kayitli_tema():
    ad = fintakip_ayarlari().value("arayuz/tema", "ana", type=str)
    return ad if ad in TEMA_ADLARI else "ana"


def temayi_uygula(kok, genis=False, zorla=False):
    durum = etkin_tema(), genis
    if not zorla and getattr(kok, "_stil_durumu", None) == durum:
        return
    if not hasattr(kok, "_yerel_stil"):
        kok._yerel_stil = kok.styleSheet()

    stil = ORTAK_STIL
    for etiket, boyut in OLCEKLER[genis].items():
        stil = stil.replace(f"@{etiket}@", f"{boyut}px")
    if zorla:
        kok.setStyleSheet("")
    kok.setPalette(QApplication.palette())
    kok.setStyleSheet(stili_renklendir(stil + "\n" + kok._yerel_stil))
    kok._stil_durumu = durum


def tasarimci_stilini_uygula(alan, menu=False):
    if not hasattr(alan, "_orijinal_stil"):
        alan._orijinal_stil = alan.styleSheet()
    alan.setStyleSheet(stili_renklendir(alan._orijinal_stil, menu))


def kategori_uyari_stilini_uygula(oge, durum):
    if oge.property("kategoriUyari") != durum:
        oge.setProperty("kategoriUyari", durum)
        oge.style().unpolish(oge)
        oge.style().polish(oge)
        oge.update()


def sorgu_formunu_temale(form):
    form.setProperty("finZemin", True)
    form.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
    dugmeler = form.findChild(QDialogButtonBox)
    if dugmeler is not None:
        dugme = dugmeler.button(QDialogButtonBox.Ok)
        if dugme is not None:
            dugme.setProperty("finDugme", "birincil")
    temayi_uygula(form)


def mesaj_goster(ebeveyn, baslik, metin, simge=QMessageBox.Information):
    kutu = QMessageBox(simge, baslik, metin, QMessageBox.Ok, ebeveyn)
    kutu.setTextFormat(Qt.PlainText)
    kutu.button(QMessageBox.Ok).setText("Tamam")
    sorgu_formunu_temale(kutu)
    kutu.exec_()


def onay_sor(ebeveyn, baslik, metin):
    kutu = QMessageBox(QMessageBox.Question, baslik, metin, QMessageBox.Yes | QMessageBox.No, ebeveyn)
    kutu.setTextFormat(Qt.PlainText)
    kutu.button(QMessageBox.Yes).setText("Evet")
    kutu.button(QMessageBox.Yes).setProperty("finDugme", "sil")
    kutu.button(QMessageBox.No).setText("Hayır")
    kutu.setDefaultButton(QMessageBox.No)
    kutu.setEscapeButton(QMessageBox.No)
    sorgu_formunu_temale(kutu)
    return kutu.exec_() == QMessageBox.Yes


def uygulama_temasini_degistir(tema):
    uygulama = QApplication.instance()
    if not hasattr(uygulama, "_fin_tema_onceki_palet"):
        uygulama._fin_tema_onceki_palet = uygulama.palette()
    uygulama.setProperty("finTakipTemasi", tema)
    palet = QPalette(uygulama._fin_tema_onceki_palet)
    if tema in PALETLER:
        for rol, renk in (
            (QPalette.Window, "#F7F4F7"), (QPalette.Base, "#FFFFFF"),
            (QPalette.AlternateBase, "#FAF6F8"), (QPalette.Button, "#FAF7F9"),
            (QPalette.Highlight, "#F2DFEA"), (QPalette.ToolTipBase, "#FFFFFF"),
        ):
            palet.setColor(rol, QColor(tema_rengi(renk, "background")))
        for rol in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText, QPalette.HighlightedText, QPalette.ToolTipText):
            palet.setColor(rol, QColor(tema_rengi("#382B36")))
            palet.setColor(QPalette.Disabled, rol, QColor(tema_rengi("#796675")))
        palet.setColor(QPalette.Link, QColor(tema_rengi("#68485E")))
        palet.setColor(QPalette.PlaceholderText, QColor(tema_rengi("#80727D")))
    uygulama.setPalette(palet)
    uygulama.setStyleSheet(stili_renklendir("""
        QMenu { color: #382B36; background: #FFFFFF; border: 1px solid #E6DCE4; padding: 4px; }
        QMenu::item { padding: 6px 24px 6px 15px; }
        QMenu::item:selected { background: #F0DCE9; color: #382B36; }
        QMenu::item:disabled { color: #796675; }
        QToolTip { color: #382B36; background: #FFFFFF; border: 1px solid #E6DCE4; }
        QScrollBar:vertical, QScrollBar:horizontal { background: #F7F4F7; border: none; margin: 0; }
        QScrollBar:vertical { width: 12px; }
        QScrollBar:horizontal { height: 12px; }
        QScrollBar::handle { background: #AD668B; border: 2px solid #F7F4F7; border-radius: 5px; }
        QScrollBar::handle:vertical { min-height: 24px; }
        QScrollBar::handle:horizontal { min-width: 24px; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
    """))
