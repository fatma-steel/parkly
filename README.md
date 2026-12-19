# Parking + EV Platform

Python 3.12 tabanlı, servis sınırları belirgin otopark ve EV şarj platformu başlangıç deposu.

Katman sözleşmesi, dosya ağacı ve kabul kriterleri için [docs/architecture.md](docs/architecture.md)
dosyasına bakın.

## Başlatma

1. `.env.example` dosyasını `.env` olarak kopyalayıp `JWT_SECRET` ve veritabanı parolasını değiştirin.
   `INTERNAL_TOKEN`, parking/charging servislerinin billing ücret uçlarına erişim anahtarıdır.
2. Docker Compose v2.20+ kurulu olduğundan emin olun; servis image'ları named build context
   ile ortak `shared/` paketini alır.
3. `docker compose up --build` çalıştırın.
4. Gateway: `http://localhost:8080`; Nginx aşağıdaki servis upstream'lerine yönlendirir.
5. İlk veri/şema hazırlığı için `make migrate` ve `make seed` çalıştırabilirsiniz.
   Migration revision ve constraint kontrol listesi için [docs/migrations.md](docs/migrations.md) dosyasına bakın.

Seed sonrası admin hesabı: `admin@example.com` / `Admin123!`.

Servisler tek PostgreSQL instance kullanır ancak `auth`, `parking`, `charging`, `billing`,
`notification`, `reporting` ve `media` şemaları ayrıdır. Her servisin `DB_SCHEMA` değeri
kendi şemasına işaret eder. Mongo başlangıç betiği `parking_ev` içinde 20 koleksiyon oluşturur.

## Servis uçları

| Servis | Gateway yolu | Doğrudan port (Compose DNS) |
| --- | --- | --- |
| Auth | `/api/auth` | `auth:8001` |
| Parking | `/api/parking` | `parking:8002` |
| Charging | `/api/charging` | `charging:8003` |
| Billing | `/api/billing` | `billing:8004` |
| Notification | `/api/notifications` | `notification:8005` |
| Reporting | `/api/reports` | `reporting:8006` |
| Media | Opsiyonel servis; Compose'e dahil edilmedi | - |

Her serviste `/health`, `/ready` ve `/api/v1/{service}/` başlangıç uçları bulunur. Servislerin
OpenAPI arayüzleri Compose ağı içinde her servisin `/docs` ve `/openapi.json` yolundadır. Gateway
health endpoint'i `GET /health` olarak açıktır; auth uçları token alımı için açık, diğer servis
uçları imzalı Bearer JWT ister.

İş endpointleri şu sözleşmeyle gelir: auth için `register`, `login`, `refresh`, `me`; parking
için `lots`, `spots`, `reservations` ve `sessions`; charging için `stations`, `chargers`,
`reservations` ve `sessions`; billing için `tariffs`, `parking-fee/calc`, `charging-fee/calc`
ve `payments`; notification için `notify` ve `me`; reporting için `daily-revenue`, `occupancy`
ve `charging-usage`. Gateway dışarıya `/api/...` yollarını yayınlar ve servislerin iç `/api/v1/...`
yollarına yönlendirir.

Her iş isteği route katmanından service katmanına, oradan repository katmanına akar. Çakışma,
durum makinesi, ücret hesabı, rol kontrolü ve idempotency kararları service katmanındadır;
route dosyalarında sorgu veya iş kuralı bulunmaz. RDBMS kullanan servislerde SQLAlchemy
metadata/model ve Alembic dizinleri hazırdır; notification/media metadata yazımları MongoDB
repository'leri üzerinden yapılır.

İlk iskeletin endpointleri izolasyonlu geliştirme için in-memory repository kullanır; gerçek
kalıcı akışa geçerken aynı service arayüzleri `SqlAlchemyRepository` ve ilgili Alembic tabloları
ile değiştirilebilir. Reporting repository'si de view sorguları eklenene kadar güvenli sıfır
değerler döndürür.

Transaction sınırı servis başınadır. Dağıtık transaction yerine oturum başlatma ve
ücretlendirme akışlarında `Idempotency-Key` ile güvenli tekrar denemeler ve gerektiğinde
billing ön provizyonunu geri alan saga-lite endpointleri kullanılacak şekilde ayrıştırılmıştır.

## Yerel geliştirme

Python 3.12 kurulu ortamda `pip install -e ".[dev]"` veya `pip install -r requirements.txt`
ile bağımlılıkları yükleyin. Tüm altyapı için `make up`, kapatmak için `make down`, loglar için
`make logs`, migration için `make migrate`, seed için `make seed`, test için `make test` ve
lint için `make lint` kullanın. `AUTO_CREATE_TABLES=true` olduğunda servisler kendi
şemalarındaki SQLAlchemy tablolarını başlangıçta oluşturur.

Servislerin kendi tabloları ve Alembic revision'ları iş alanı modelleri eklendikçe ilgili
`services/<service>/` dizininde tutulmalıdır. Şema dışı okuma için servis çağrısı veya raporlama
view'i kullanın; servisler arası foreign key oluşturmayın.

## Geliştirme ilkeleri

- Her servisin kendi API'si, SQLAlchemy metadata'sı ve Alembic geçmişi olur.
- `shared/py_common` yalnızca altyapı yardımcıları içerir; iş kuralları burada tutulmaz.
- Servisler arası HTTP çağrılarında ortak async istemci kullanılabilir.
- `shared/py_common/clients.py` içinde timeout ve retry kullanan billing istemcisi bulunur;
  charging akışı ücret ön hesaplamasını bu istemci üzerinden billing'e taşıyabilir.
- Parola ve JWT sırları `.env` ile sağlanır; gerçek sırlar repoya eklenmez.
- SOAP/WSDL ve graph recommendation servisi ihtiyaç halinde bağımsız olarak eklenebilir.
