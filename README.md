# Corporate Twitter

Un serviciu de microblogging corporativ (similar cu Twitter), construit ca proiect educațional pentru cursul **Python Advanced**. Aplicația folosește o arhitectură full-stack cu **Flask** (backend), **Vue.js** (frontend) și **PostgreSQL** (bază de date), livrată prin **Docker Compose**.

## 🏗️ Arhitectură

```
┌─────────────────────────────────────────────────┐
│                  Client (Browser)                │
└──────────────────────┬──────────────────────────┘
                       │ Port 80
                       ▼
┌─────────────────────────────────────────────────┐
│              Nginx Container                     │
│  - Servește frontend static (Vue.js SPA)         │
│  - Reverse proxy pentru /api → Flask:5000       │
│  - Servește fișiere media încărcate              │
└──────────────────────┬──────────────────────────┘
                       │ Docker network
                       ▼
┌─────────────────────────────────────────────────┐
│          Flask + Gunicorn Container              │
│  - Python 3.12-slim                             │
│  - 4 workers Gunicorn                           │
│  - 18 endpoint-uri API                          │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────┐
│          PostgreSQL 15 Container                 │
│  - Bază de date: twitter_db                     │
│  - Tabele: users, tweets, likes, follows,       │
│    media, bookmarks, notifications               │
└─────────────────────────────────────────────────┘
```

## 🚀 Instalare și rulare

### Cerințe

- **Docker** și **Docker Compose** instalate pe sistem
- Portul **80** disponibil

### Rulare rapidă

```bash
git clone <repository-url>
cd Corporate_Twitter
docker compose up -d --build
```

Aplicația este disponibilă la: **http://localhost**

### Oprire și resetare

```bash
# Oprire containere
docker compose down

# Oprire și ștergere date (resetare completă)
docker compose down -v
```

## 🔑 Autentificare

Autentificarea se face prin header-ul **`api-key`** care identifică utilizatorul în baza de date. Nu există înregistrare de utilizatori — este o rețea corporativă, utilizatorii sunt creați extern.

**Utilizator implicit (seed):**

| Câmp | Valoare |
|------|---------|
| Nume | Test |
| API Key | `test` |

### Exemplu de cerere

```bash
curl -H 'api-key: test' http://localhost/api/users/me
```

Răspuns:
```json
{
  "result": true,
  "user": {
    "id": 1,
    "name": "Test",
    "avatar": null,
    "followers": [],
    "following": []
  }
}
```

## 📡 Endpoint-uri API

Toate endpoint-urile necesită header-ul `api-key: test` pentru autentificare.

### Utilizatori

| Metodă | Endpoint | Descriere |
|--------|----------|-----------|
| `GET` | `/api/users/me` | Profilul meu (utilizatorul autentificat) |
| `GET` | `/api/users/<id>` | Profilul altui utilizator |
| `PUT` | `/api/me` | Editare profil (nume, descriere, website) |
| `POST` | `/api/users/<id>/follow` | Follow un utilizator |
| `DELETE` | `/api/users/<id>/follow` | Unfollow un utilizator |

### Tweet-uri

| Metodă | Endpoint | Descriere |
|--------|----------|-----------|
| `POST` | `/api/tweets` | Creare tweet nou |
| `GET` | `/api/tweets` | Feed de tweet-uri de la utilizatorii follow-u-iți |
| `PATCH` | `/api/tweets` | Editare conținutul unui tweet |
| `DELETE` | `/api/tweets/<id>` | Ștergere tweet (doar de autor) |
| `POST` | `/api/tweets/<id>/likes` | Like la un tweet |
| `DELETE` | `/api/tweets/<id>/likes` | Unlike de la un tweet |
| `POST` | `/api/tweets/<id>/bookmark` | Salvare tweet în bookmarks |
| `DELETE` | `/api/tweets/<id>/bookmark` | Eliminare din bookmarks |

### Explore și Bookmarks

| Metodă | Endpoint | Descriere |
|--------|----------|-----------|
| `GET` | `/api/explore` | Tweet-uri populare din toată platforma |
| `GET` | `/api/bookmarks` | Tweet-urile salvate de utilizator |

### Notificări

| Metodă | Endpoint | Descriere |
|--------|----------|-----------|
| `GET` | `/api/notifications` | Notificările utilizatorului |
| `POST` | `/api/notifications/<id>/read` | Marchează notificare ca citită |
| `POST` | `/api/notifications/read-all` | Marchează toate ca citite |

### Media

| Metodă | Endpoint | Descriere |
|--------|----------|-----------|
| `POST` | `/api/medias` | Upload fișier imagine (form-data: `file`) |

### Documentație interactivă

Documentația **Swagger** este disponibilă la: **http://localhost/apidocs**

## 📋 Formate de cerere/răspuns

### Creare tweet

```bash
curl -X POST -H 'api-key: test' -H 'Content-Type: application/json' \
  -d '{"tweet_data": "Primul meu tweet!", "tweet_media_ids": []}' \
  http://localhost/api/tweets
```

Răspuns:
```json
{"result": true, "tweet_id": 1}
```

### Upload imagine

```bash
curl -X POST -H 'api-key: test' \
  -F 'file=@poza.jpg' \
  http://localhost/api/medias
```

Răspuns:
```json
{"result": true, "media_id": 1}
```

### Feed de tweet-uri (cu paginare)

```bash
curl -H 'api-key: test' 'http://localhost/api/tweets?offset=0&limit=20'
```

Răspuns:
```json
{
  "tweets": [
    {
      "id": 1,
      "content": "Primul meu tweet!",
      "author": {"id": 1, "name": "Test", "avatar": null},
      "stamp": "2026-10-28T12:00:00+00:00",
      "likes": [{"user_id": 1}],
      "likes_count": 1,
      "attachments": []
    }
  ],
  "total": 1
}
```

### Răspuns eroare

```json
{"result": false, "error_type": "auth", "error_message": "Invalid API key"}
```

Tipuri de erori: `auth`, `not_found`, `already_exists`, `forbidden`, `database`, `validation`

## 🗄️ Baza de date

**PostgreSQL 15** cu următoarele tabele:

| Tabel | Descriere | Câmpuri principale |
|-------|-----------|-------------------|
| `users` | Utilizatori | `id`, `name`, `api_key`, `avatar`, `description`, `website`, `created_at` |
| `tweets` | Tweet-uri | `id`, `content`, `author_id`, `created_at` |
| `likes` | Like-uri | `id`, `user_id`, `tweet_id` |
| `follows` | Relații follow | `follower_id`, `following_id` |
| `media` | Fișiere media | `id`, `filename`, `path`, `tweet_id` |
| `bookmarks` | Tweet-uri salvate | `user_id`, `tweet_id` |
| `notifications` | Notificări | `id`, `user_id`, `type`, `from_user_id`, `tweet_id`, `created_at`, `is_read` |

Tabelele sunt create automat la prima rulare a aplicației prin SQLAlchemy.

### Notificări automate

Sistemul creează automat notificări la următoarele evenimente:
- **Like**: când un utilizator dă like la un tweet, autorul primește o notificare
- **Follow**: când un utilizator dă follow, utilizatorul urmărit primește o notificare

## 🛠️ Tehnologii

| Componentă | Tehnologie |
|-----------|-----------|
| Backend | Flask 3.1.3 + Gunicorn 26.2.0 |
| Frontend | Vue.js (SPA compilat) |
| Bază de date | PostgreSQL 15 |
| ORM | SQLAlchemy 2.0 |
| Documentație API | Flask-Swagger-UI |
| Reverse proxy | Nginx 1.27 |
| Containerizare | Docker Compose |
| Limbaj | Python 3.12 |

## 📂 Structura proiectului

```
Corporate_Twitter/
├── app/
│   ├── __init__.py          # Pachet Python
│   ├── app.py               # Aplicație Flask + 18 endpoint-uri API
│   └── models.py            # Modele SQLAlchemy + seed utilizator
├── docker/
│   └── Dockerfile           # Imagine Python 3.12 + dependențe
├── static/                  # Frontend Vue.js compilat
│   ├── js/
│   └── css/
├── templates/
│   └── index.html           # Shell HTML pentru SPA
├── docker-compose.yaml      # Orchestrare 3 servicii
├── nginx.conf               # Configurație Nginx
├── requirements.txt         # Dependențe Python
└── README.md                # Acest fișier
```

## 🔧 Configurare

### Variabile de mediu

| Variabilă | Descriere | Valoare implicită |
|-----------|-----------|-------------------|
| `DATABASE_URL` | Conexiune PostgreSQL | `postgresql://twitter_user:twitter_pass@db:5432/twitter_db` |

### Porturi

| Port | Serviciu |
|------|---------|
| 80 | Nginx (frontend + API proxy) |
| 5000 | Flask/Gunicorn (interior container) |
| 5432 | PostgreSQL (interior container) |

### Volume

| Volum | Descriere |
|-------|-----------|
| `postgres_data` | Date persistente PostgreSQL |
| `media` | Fișiere media încărcate de utilizatori |

## ⚠️ Limitări cunoscute

1. **Frontend compilat** — Fișierele Vue.js sunt doar output compilat (webpack). Codul sursă `.vue` nu este în repository. Modificări frontend necesită recompilare din surse originale.

2. **Login automat** — Componenta `LoginView` are un template gol. Autentificarea se face automat la încărcarea paginii cu `api-key: test` hardcodat în Vuex store.

3. **Funcționalități incomplete** — Următoarele butoane din meniu nu au backend implementat:
   - **Списки (Lists)** — liste de utilizatori
   - **Сообщения (Messages)** — mesaje directe

4. **Mediu de dezvoltare** — Cache-ul este dezactivat în Nginx pentru dezvoltare. Pentru producție, activați cache-ul în `nginx.conf`.

5. **Fără HTTPS** — Aplicația rulează pe HTTP plain. Pentru producție, configurați SSL/TLS.

## 📝 Note

- Proiect educațional pentru cursul **Python Advanced**
- Specificația completă se găsește în fișierul `Итоговый проект «Python Advanced».pdf`
- Pentru testare API, folosiți Swagger la `http://localhost/apidocs` sau `curl` cu header-ul `api-key: test`
