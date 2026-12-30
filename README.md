# FinTakip

FinTakip, gelir ve giderleri kaydetmek, aylık harcamalara sınır koymak ve bütçeyi grafiklerle incelemek için geliştirilmiş Türkçe bir masaüstü uygulamasıdır. 2026–2027 güz döneminde Görsel Programlama dersi kapsamında hazırlanmıştır.

## Ekranlar

| Ekran | Neler yapılabilir? |
| --- | --- |
| **Gösterge Paneli** | Gelir, gider ve bakiye özetini, son beş işlemi ve harcama grafiklerini görüntüleme. Aylık harcama limiti belirleme, bütçe uyarılarını görme ve takvimden hatırlatıcıları yönetme. |
| **Gelir/Gider Yönetimi** | İşlem ekleme, listeleme, düzenleme ve silme. İşlemleri arama, tarih, kategori, tür ve tutara göre filtreleme, sıralama ve yıldızlayarak öne çıkarma. |
| **Bütçe ve Kategoriler** | Gelir ve gider kategorilerini yönetme, gider kategorilerine ay bazında limit koyma ve limit kullanımını ilerleme çubuklarıyla takip etme. |
| **Analiz ve Rapor** | Seçilen tarih aralığına ve kategoriye göre gelir ve giderleri karşılaştırma, harcama dağılımını inceleme ve filtrelenen işlemleri CSV olarak dışa aktarma. |

## Diğer özellikler

| Özellik | Açıklama |
| --- | --- |
| **Misafir oturumu** | Örnek işlemler, bütçe limitleri ve hatırlatıcılarla uygulamayı hesap oluşturmadan inceleme. |
| **Yerel hesaplar** | Kullanıcı ve yönetici oturumları. Finans kayıtları her oturum için ayrı tutulur. |
| **Hatırlatıcılar** | Takvimde renkli hatırlatıcılar oluşturma ve aylık tekrar ayarlama. |
| **Temalar** | Ana tema, aydınlık ve koyu tema seçenekleri. |
| **Hava durumu** | Seçilen şehrin hava durumunu gösterge panelinde görüntüleme. |

## Windows'ta kurulum

1. **Python 3.12** kurulumunda **Add python.exe to PATH** seçeneğini işaretleyin.
2. **MongoDB Community Server**'ı kurun ve servisi başlatın. [MongoDB Windows kurulum rehberi](https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-windows/)
3. Projeyi klonlayın veya GitHub'dan ZIP olarak indirip çıkarın.
4. PowerShell'i `main.py` ve `requirements.txt` dosyalarının bulunduğu klasörde açıp şu komutları çalıştırın.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Uygulama, `mongodb://127.0.0.1:27017` adresindeki yerel MongoDB servisine bağlanır. Finans kayıtları `fintakip` veritabanındaki `finans_kayitlari` koleksiyonunda saklanır. Bağlantı uyarısı alırsanız MongoDB servisinin çalıştığını kontrol edin.

## Örnek verilerle deneyin

MongoDB çalışıyorsa Misafir oturumu ilk açıldığında örnek veriler otomatik yüklenir.

1. **Gösterge Paneli** üzerinden bakiyeyi ve takvimdeki hatırlatıcıları inceleyin.
2. **Gelir/Gider Yönetimi** ekranında `Market` sözcüğünü aratın ve bir işlemi yıldızlayın.
3. **Bütçe ve Kategoriler** ekranında **Market (örnek)** kategorisinin limit kullanımına bakın.
4. **Analiz ve Rapor** ekranında bir tarih aralığı seçin ve işlemleri CSV olarak dışa aktarın.

## Kullanılan teknolojiler

| Teknoloji | Projedeki kullanımı |
| --- | --- |
| **Python 3.12** | Uygulama mantığı ve finansal hesaplamalar |
| **PyQt5, Qt Designer ve QSS** | Masaüstü arayüzü, ekran tasarımları ve temalar |
| **MongoDB ve PyMongo** | Finans kayıtlarını kalıcı olarak saklama |
| **Qt QSettings** | Yerel hesap bilgilerini ve arayüz tercihlerini saklama |
| **[Open-Meteo API](https://open-meteo.com/)** | Şehir arama ve hava durumu verilerini alma |

## Temel dosyalar

| Dosya | Görevi |
| --- | --- |
| [main.py](main.py) | Uygulamayı başlatır ve ekran güncellemelerini yönetir. |
| [sayfalar.py](sayfalar.py) | Ekranları oluşturur ve menü geçişlerini bağlar. |
| [finans_deposu.py](finans_deposu.py) | Finans kayıtlarını MongoDB'den okur ve kaydeder. |
| [misafir_ornekleri.py](misafir_ornekleri.py) | Misafir oturumunun örnek verilerini oluşturur. |
| [requirements.txt](requirements.txt) | Python bağımlılıklarını listeler. |
