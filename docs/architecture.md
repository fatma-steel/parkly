# Otopark + EV Şarj Yönetim Sistemi

## Dosya ağacı

```text
parking-ev/
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
├── run_service.py
├── sitecustomize.py
├── gateway/
│   ├── Dockerfile
│   ├── app.py
│   └── nginx.conf
├── shared/py_common/
│   ├── app_factory.py
│   ├── auth.py
│   ├── clients.py
│   ├── config.py
│   ├── db.py
│   ├── errors.py
│   ├── http_client.py
│   ├── logging.py
│   ├── mongo.py
│   ├── pagination.py
│   ├── repository.py
│   ├── security.py
│   └── sql_repository.py
├── services/
│   ├── auth_service/
│   ├── parking_service/
│   ├── charging_service/
│   ├── billing_service/
│   ├── notification_service/
│   ├── reporting_service/
│   └── media_service/
│       ├── pyproject.toml
│       ├── Dockerfile
│       ├── app/{main.py,api,services,db,schemas,core,dependencies.py}
│       ├── alembic.ini
│       ├── alembic/{env.py,versions}
│       └── tests/
├── infra/
│   ├── postgres/init.sql
│   ├── mongo/init.js
│   └── seed/{seed_postgres.py,seed_mongo.py}
└── docs/{architecture.md,openapi/}
```

Her servis aynı katman sözleşmesini uygular: `api → services → db/repositories`. Route
fonksiyonları yalnızca HTTP bağımlılıklarını, schema dönüşünü ve service çağrısını içerir.
Çakışma, ücret, durum makinesi ve compensation kararları service katmanındadır.

## Kabul kriterleri

- Python 3.12 ve bağımlılıklar `pip install -r requirements.txt` ile kurulabilir.
- `python run_service.py <service>` ilgili FastAPI uygulamasını başlatır.
- Her FastAPI uygulaması `/health`, `/ready`, `/docs` ve `/openapi.json` yayınlar.
- Gateway Nginx üzerinden `http://localhost:8080` adresinde çalışır.
- Auth JWT üretir; gateway ve servis dependency'leri token/rol doğrular.
- PostgreSQL servis başına şema kullanır; cross-schema foreign key yoktur.
- ORM constraint'leri ve Alembic constraint'leri aynı iş kuralını taşır.
- Reporting migration'ı daily revenue, occupancy ve charging usage view'lerini tanımlar.
- MongoDB notification, media ve audit koleksiyonlarını barındırır.
- Session start/end endpoint'leri `Idempotency-Key` kabul eder.
- Charging service billing service'e HTTP ile ücret hesaplatmayı dener; erişim yoksa lokal
  güvenli fallback kullanır.

## Manuel adımlar

1. `.env.example` dosyasını `.env` olarak kopyalayın ve `JWT_SECRET` değerini değiştirin.
2. Docker Desktop'ı başlatın.
3. `docker compose up --build` çalıştırın.
4. `POST /api/auth/register` ile DRIVER kullanıcısı oluşturun; yönetici için seed hesabını
   (`admin@example.com` / `Admin123!`) kullanın.
5. `POST /api/auth/login` cevabındaki access token'ı Bearer olarak kullanın.
6. `/docs` üzerinden lot, spot, station, charger, session ve payment akışlarını deneyin.
7. Migration kullanmak için ilgili servis dizininde `alembic upgrade head` çalıştırın.
8. Geliştirme modunda yalnızca bir servisi çalıştırmak için örneğin
   `python run_service.py parking --reload` komutunu kullanın.

## Servis diyagramı

```mermaid
flowchart LR
    client[Web / Mobile Client] --> gateway[Nginx API Gateway<br/>JWT auth_request + rate limit]
    gateway --> auth[auth-service<br/>:8001]
    gateway --> parking[parking-service<br/>:8002]
    gateway --> charging[charging-service<br/>:8003]
    gateway --> billing[billing-service<br/>:8004]
    gateway --> notification[notification-service<br/>:8005]
    gateway --> reporting[reporting-service<br/>:8006]

    parking -->|fee calculation<br/>X-Internal-Token| billing
    charging -->|fee calculation<br/>X-Internal-Token| billing
    parking -->|session events<br/>X-Internal-Token| notification
    charging -->|session events<br/>X-Internal-Token| notification

    auth --> authdb[(PostgreSQL auth schema)]
    parking --> parkingdb[(PostgreSQL parking schema)]
    charging --> chargingdb[(PostgreSQL charging schema)]
    billing --> billingdb[(PostgreSQL billing schema)]
    notification --> mongo[(MongoDB parking_ev)]
    reporting -. read-only views .-> parkingdb
    reporting -. read-only views .-> billingdb
```

## Veri akışları

1. İstemci `/api/*` isteğini Nginx'e gönderir. Nginx, `/api/auth/*` dışındaki
   isteklerde `/_auth_verify` alt isteğiyle auth-service'in JWT doğrulamasını
   yapar; başarılı isteği ilgili servisin `/api/v1/*` yoluna yönlendirir.
2. Nginx `X-Request-ID` yoksa bir kimlik üretir; varsa istemcinin kimliğini korur.
   Bu değer proxy header'ı ile upstream'e gider. Servis middleware'i aynı değeri
   log context'ine ve response header'ına yazar.
3. Park veya şarj oturumu başlatıldığında yerel servis transaction'ı/SP çağrısı
   önce tamamlanır. Ardından servis, `ServiceClient` ile notification-service'e
   olay gönderir. Bildirim başarısız olsa bile oturum geri alınmaz; olay/audit
   kaydı üzerinden tekrar denenebilir.
   Billing için ayrıca bir pre-auth endpoint'i açılırsa aynı adımda opsiyonel
   pre-auth çağrısı eklenebilir; mevcut sözleşmede ücret hesabı oturum bitişindedir.
4. Oturum bitişinde parking/charging servisi billing-service'e ücret hesabı için
   `X-Internal-Token` ile çağrı yapar. `ServiceClient` timeout, bounded retry ve
   mevcut `X-Request-ID` aktarımını sağlar. Billing erişilemezse yerel kapanış
   korunur ve ücret daha sonra telafi edilebilir.
5. Reporting yalnızca PostgreSQL view'larını `SELECT` ile okur; diğer servislerin
   tablolarına yazmaz.

## Hata senaryoları

| Senaryo | Sonuç |
|---|---|
| JWT yok, geçersiz veya süresi dolmuş | Gateway `401` döndürür; upstream'e istek gitmez. |
| Kullanıcı rolü yetersiz | Ortak dependency `403` ve standart hata gövdesi döndürür. |
| Rezervasyon/oturum aralığı çakışması | Service katmanı `409` döndürür; transaction değişmez. |
| Billing timeout veya 5xx | Bounded retry uygulanır; oturum kapanışı korunur, `fee` boş kalır. |
| Notification erişilemiyor | Saga-lite adımı best-effort olarak loglanır; ana oturum transaction'ı geri alınmaz. |
| Upstream tamamen kapalı | Gateway veya FastAPI gateway `503 UPSTREAM_UNAVAILABLE` döndürür. |
| Rate limit aşımı | Nginx isteği `429` ile sınırlar; `burst=40`, temel hız `20r/s`'dir. |

Nginx yapılandırması üretimde kullanılan gateway'dir. `gateway/app.py` ise aynı
route sözleşmesini taşıyan, geliştirme ve tek proses çalıştırma için kullanılabilen
FastAPI alternatifidir.
