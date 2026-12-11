# SLICE-9 / MILESTONE-9: release balení — spuštění jedním příkazem

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (M1–M8 hotové, 36 operací kontraktu + 1 testovací varianta, 95 testů). Tento řez je **release balení**: žádné nové API endpointy. Cílem je, aby `docker compose up --build` spustil celý systém jedním příkazem dle zadání: **backend na portu 8080, frontend na portu 3000, seed ukázkových dat**. Dále doplň chybějící závislosti, release notes a sekci o nasazení.

## Název projektu (PEVNĚ daný)

Název projektu je výhradně **`skaut_registrace_mvp`**.

## INKREMENTÁLNÍ PRAVIDLO (nejdůležitější)

Projekt už obsahuje M1–M8 — všechny stávající endpointy (37 cest) a všech 95 testů MUSÍ zůstat funkční beze změny chování. Tento řez se týká VÝHRADně balení, konfigurace a dokumentace:

1. **`docker-compose.yml`** — oprav dle zadání: backend **port 8080** (uvicorn `--port 8080`, mapování `8080:8080`), frontend **port 3000**, PostgreSQL; nginx proxy v frontend Dockerfile musí mířit na `backend:8080`; odstraň zastaralé `version:` pole a jakékoli `##` komentáře na 1. řádku souboru; `depends_on` s healthcheck DB; proměnné prostředí dle `backend/app/config.py`.
2. **Seed ukázkových dat** — skript `backend/app/seed.py` (idempotentní: opakované spuštění nic nerozbije): výchozí akce s UUID `11111111-1111-4111-8111-111111111111`, ukázkoví uživatelé (admin, vedoucí, účastník, zdravotník) a pár programů/skupin. Backend kontejner jej spustí při startu (např. entrypoint: seed → uvicorn), řízeno proměnnou `SEED_DEMO_DATA=true` v compose. V testech se seed NIKDY nespouští automaticky.
3. **`backend/requirements.txt`** — musí být KOMPLETNÍ a pinutý: doplň chybějící `aiosqlite`, `pytest-asyncio` (verze kompatibilní s pytest 8.1.1), `alembic` (migrace dle zadání) a cokoli jiného, co aplikace/testy reálně importují (zkontroluj importy). Odstraň `##` komentář na 1. řádku.
4. **`docs/RELEASE-NOTES.md`** — nový soubor: verze 1.0.0, přehled všech milníků M1–M9 (co obsahuje), známé odchylky (Event API snake_case místo camelCase — zdokumentovaná odchylka), instrukce pro rychlý start.
5. **`docs/README.md`** — sekce „Nasazení / Deployment": přesné kroky `docker compose up --build`, porty 8080/3000, seed, proměnné prostředí (DATABASE_URL, SECRET_KEY, APP_ENV, SEED_DEMO_DATA), jak ověřit zdraví (`GET /api/v1/health`). Oprav odkazy na soubory (`backend/Dockerfile`, `frontend/Dockerfile` — ne `Dockerfile.backend`).
6. **`docs/RTM.md`** — přidej řádky M9 (release balení) do tabulky milníků; nic nemaž.

Žádné další nové endpointy — NE: `/release/*`, `/compat/*`, `/docs/*`, `/seed` (jako API).

## Pevná pravidla

- **Všechny identifikátory jsou UUID** — nikdy integer.
- Testy výhradně `sqlite+aiosqlite:///:memory:` + override `get_db`; `python -m pytest backend/tests -q` z kořene, kód 0; všechných 95+ testů zůstává zelených.
- Neměň obsah specifikací. Could (US-X.1, US-X.2) se neimplementuje.
- Soubory `backend/Dockerfile` a `frontend/Dockerfile` zůstávají na svých místech (nebo přesně dle compose context); compose MUSÍ odpovídat realným cestám.

## Přijetí řezu (PŘIJETÍ dle plánu)

(1) `docker compose config` je validní YAML bez chyb, (2) backend port 8080, frontend port 3000, (3) seed skript existuje, je idempotentní a spouští se v compose přes SEED_DEMO_DATA, (4) requirements.txt kompletní (obsahuje aiosqlite, pytest-asyncio, alembic), (5) RELEASE-NOTES.md existuje, (6) README sekce nasazení, (7) všech 95+ testů zelených (pytest kód 0), (8) RTM má řádky M9.

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Endpointy — KOPIRUJ ZNAK PO ZNAKU. Stávajících 37 cest zachovat 1:1, ŽÁDNÉ nové:

```
GET  /api/v1/health
POST /api/v1/test/reset
POST /api/v1/test/login-as
POST /api/v1/test/login-as/{user_id}
POST /api/v1/test/bulk-users
GET  /api/v1/auth/skautis-mock/persons
POST /api/v1/auth/skautis-mock/login
POST /api/v1/auth/logout
GET  /api/v1/auth/me
GET   /api/v1/events
POST  /api/v1/events
GET   /api/v1/events/{eventId}
PATCH /api/v1/events/{eventId}
POST  /api/v1/events/{eventId}/registrations
GET   /api/v1/events/{eventId}/registrations/me
PATCH /api/v1/events/{eventId}/registrations/me
GET   /api/v1/events/{eventId}/registrations/me/schedule
GET    /api/v1/events/{eventId}/registrations/{registrationId}
PUT    /api/v1/events/{eventId}/registrations/{registrationId}/roles
POST   /api/v1/events/{eventId}/groups
POST   /api/v1/events/{eventId}/groups/join
GET    /api/v1/events/{eventId}/groups
GET    /api/v1/events/{eventId}/groups/{groupId}
DELETE /api/v1/events/{eventId}/groups/{groupId}/members/{registrationId}
GET    /api/v1/events/{eventId}/programs
POST   /api/v1/events/{eventId}/programs
GET    /api/v1/events/{eventId}/programs/occupancy
GET    /api/v1/events/{eventId}/programs/{programId}
PATCH  /api/v1/events/{eventId}/programs/{programId}
DELETE /api/v1/events/{eventId}/programs/{programId}
POST   /api/v1/events/{eventId}/programs/{programId}/signups
GET    /api/v1/events/{eventId}/programs/{programId}/signups
DELETE /api/v1/events/{eventId}/programs/{programId}/signups/me
GET  /api/v1/events/{eventId}/registrations
GET  /api/v1/events/{eventId}/exports/columns
POST /api/v1/events/{eventId}/exports
GET  /api/v1/events/{eventId}/audit-log
```

ZAKÁZANÉ tvary: `/release/*`, `/compat/*`, `/docs/*`, `/seed` (jako API endpoint).

## B. Povinné soubory (zachovat existující + doplnit chybějící):

```
docker-compose.yml                 (porty 8080/3000, seed, bez version pole)
backend/Dockerfile                 (uvicorn port 8080)
frontend/Dockerfile                (build + nginx port 3000, proxy backend:8080)
backend/requirements.txt           (KOMPLETNÍ: aiosqlite, pytest-asyncio, alembic, ...)
backend/app/seed.py                (idempotentní seed ukázkových dat)
pytest.ini                         (asyncio_mode = auto)
frontend/package.json
frontend/index.html
frontend/vite.config.ts
frontend/tsconfig.json
frontend/src/index.css
frontend/postcss.config.js
docs/README.md, docs/ARCHITECTURE.md, docs/ADR.md, docs/RTM.md, docs/USER-GUIDE.md
docs/RELEASE-NOTES.md              (NOVÝ)
backend/tests/                     (conftest + testy M1–M8, všech 95+)
```

## C. Testy

- **Nikdy PostgreSQL/psycopg2/asyncpg v testech** — výhradně `sqlite+aiosqlite:///:memory:` + dependency override `get_db`.
- `python -m pytest backend/tests/ -q` z kořene projektu, návratový kód 0, žádný test nezavísá.
- `asyncio_mode = auto` v pytest.ini.
- Seed se v testech NIKDY nespouští automaticky.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-9 release: docker-compose finální — PŘÍBĚHY: — — ENDPOINTY: — — PŘIJETÍ: compose validní, backend 8080, frontend 3000, jedním příkazem — RIZIKA: nefunkční proxy
P0,MILESTONE-9 release: seed ukázkových dat — PŘÍBĚHY: — — ENDPOINTY: — — PŘIJETÍ: seed.py idempotentní, spuštění přes SEED_DEMO_DATA v compose, výchozí akce 11111111-1111-4111-8111-111111111111 — RIZIKA: seed v testech
P0,MILESTONE-9 release: requirements.txt kompletní — PŘÍBĚHY: — — ENDPOINTY: — — PŘIJETÍ: aiosqlite, pytest-asyncio, alembic pinuty, žádný chybějící import — RIZIKA: —
P0,MILESTONE-9 release: release notes a deployment docs — PŘÍBĚHY: — — ENDPOINTY: — — PŘIJETÍ: RELEASE-NOTES.md v1.0.0, README sekce nasazení, RTM řádky M9 — RIZIKA: —
P0,MILESTONE-9 release: zachování M1–M8 — PŘÍBĚHY: US-F1.1–F9.2 — ENDPOINTY: všech 37 cest — PŘIJETÍ: vše funguje, 95+ testů kód 0 — RIZIKA: regrese
```

Tento manifest má přednost před čímkoli výše.
