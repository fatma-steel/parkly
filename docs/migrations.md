# Alembic migration kontrol listesi

Her PostgreSQL servisi bağımsız `alembic_version` tablosu ve `0001`–`0005`
revision zinciri kullanır. `Makefile` ve seed container migration'ları auth,
parking, charging, billing ve reporting sırasıyla çalıştırır.

## Revision sözleşmesi

| Revision | İçerik |
|---|---|
| `0001_initial` | Şema, tablolar ve tablo constraint'leri |
| `0002_views` | Beş `CREATE OR REPLACE VIEW` |
| `0003_procedures` | İki stored procedure / fee procedure API |
| `0004_functions` | İki kullanıcı tanımlı function |
| `0005_indexes` | Composite ve durum/tarih sorgu index'leri |

## Constraint kontrol listesi

### auth

- [x] `users`, `roles`, `user_roles`, `refresh_tokens` üzerinde primary key
- [x] `user_roles` ve `refresh_tokens` üzerinde named foreign key + `ON DELETE`
- [x] `users.email`, `roles.code`, `refresh_tokens.token_hash` UNIQUE
- [x] E-posta regex'i ve rol kodu CHECK
- [x] Kimlik, parola, token ve zaman alanlarında NOT NULL
- [x] `is_active` ve `revoked` Boolean DEFAULT değerleri

### parking

- [x] Beş tablo için primary key
- [x] Spot, rezervasyon ve session ilişkilerinde foreign key
- [x] `vehicles.plate` ve `(parking_spots.lot_id, code)` UNIQUE
- [x] Kapasite, durum ve tarih aralığı CHECK
- [x] Gerekli alanlarda NOT NULL ve durum/floor DEFAULT
- [x] Rezervasyon ve aktif session için PostgreSQL EXCLUDE overlap constraint

### charging

- [x] İstasyon, charger, rezervasyon ve session primary key
- [x] Charger/rezervasyon/session foreign key ilişkileri
- [x] `chargers.code` UNIQUE
- [x] `power_kw`, `kwh_used`, durum ve tarih aralığı CHECK
- [x] NOT NULL ve charger/session durum DEFAULT değerleri
- [x] Rezervasyon ve aktif session için PostgreSQL EXCLUDE overlap constraint

### billing

- [x] Tariff, payment ve invoice primary key
- [x] `invoices.payment_id` foreign key
- [x] Tariff code, invoice number ve `(session_type, session_id)` UNIQUE
- [x] Tutar, tarife türü ve validity aralığı CHECK
- [x] Para birimi/status DEFAULT ve parasal alanlarda NOT NULL
- [x] Idempotent ödeme composite UNIQUE constraint'i

### reporting

Reporting servisi read-only'dir; tablo sahibi değildir. Bu nedenle tablo constraint'i
yerine kaynak servislerin constraint'lerini kullanan beş view yayınlar. Kaynak tablo
index'leri parking, charging ve billing `0005_indexes` revision'larında oluşturulur.

## Doğrulama komutları

```bash
make migrate

# Her servis için
docker compose exec postgres psql -U parking_app -d parking_ev -c '\d+ parking.parking_sessions'
docker compose exec postgres psql -U parking_app -d parking_ev -c '\dv parking.*'
docker compose exec postgres psql -U parking_app -d parking_ev -c \
  "SELECT parking.fn_is_spot_available('spot-id', now(), now() + interval '1 hour');"
docker compose exec postgres psql -U parking_app -d parking_ev -c \
  "CALL parking.sp_start_parking_session('spot-id','vehicle-id','user-id');"
```

Reporting migration'ı diğer servis view'ları oluşturulduktan sonra çalışmalıdır;
`make migrate` bu sıralamayı sağlar.
