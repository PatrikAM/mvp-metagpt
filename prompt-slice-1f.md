# SLICE-1 / MILESTONE-1: Infrastruktura, zdraví, testovací endpointy a skautIS autentizace

Implementuj **pouze tento vertikální řez** projektu MVP registračního systému akcí pro Junák – český skaut, z. s. Schválený plán (MILESTONE-1) pokrývá příběhy `US-F1.1` (přihlášení přes simulaci skautIS s předvyplněním údajů) a `US-F1.2` (odhlášení a ochrana stránek). Specifikace `user-stories.md` a `openAPI.yaml` (závazný API kontrakt) jsou připojeny na konci tohoto zadání.

## Název projektu (PEVNĚ daný)

Název projektu (pole „Project Name“ v PRD i adresář) je výhradně **`skaut_registrace_mvp`**. Projekt začíná novým adresářem — strukturu zakládej s ohledem na růst v dalších řezech (backend + frontend ve stejném projektu).

## Kontrolní seznam endpointů (koncový stav po tomto řezu — přesně těchto 8, doslovné cesty z `openAPI.yaml`, globální prefix `/api/v1`, nic víc, nic míň)

1. `GET /api/v1/health`
2. `POST /api/v1/test/reset`
3. `POST /api/v1/test/login-as`
4. `POST /api/v1/test/bulk-users`
5. `GET /api/v1/auth/skautis-mock/persons`
6. `POST /api/v1/auth/skautis-mock/login`
7. `POST /api/v1/auth/logout`
8. `GET /api/v1/auth/me`

ZAKÁZÁNO implementovat cokoliv z pozdějších řezů: žádné `events.py`, žádné `/registrations`, `/groups`, `/programs`, `/exports`, `/audit-log`, žádné vymyšlené cesty (tvar je vždy `/auth/skautis-mock/...`, nikoli `/skautis-sim`; `/test/reset`, nikoli `/reset-db`).

## Rozsah řezu end-to-end

- **Infrastruktura:** `docker-compose.yml` (backend 8080, frontend 3000, PostgreSQL 16+, seed dat), `Dockerfile` (backend, frontend), spuštění `docker compose up --build`. Při `APP_ENV=test` jsou aktivní `/test/*` endpointy a existuje výchozí akce s fixním UUID `11111111-1111-4111-8111-111111111111` (seed).
- **Backend:** FastAPI, pydantic-settings (`APP_ENV`), SQLAlchemy async + Alembic, simulace skautISu (mock katalog osob + login vydávající token/session), chráněné endpointy (401 bez platné session/tokenu), `/health`.
- **Frontend:** React 18 + TypeScript + Vite + TailwindCSS, přihlašovací obrazovka skautIS simulace v češtině, odhlášení, ochrana nepřihlášeného přístupu (redirect na login), responzivní, WCAG A/AA.
- **Testy:** pytest (unit + integrační), pokrývají akceptační kritéria `US-F1.1` a `US-F1.2` a všech 8 endpointů; neinteraktivní běh z kořene projektu, návratový kód 0; všechny závislosti uvedeny v `requirements.txt`.
- **Dokumentace:** založ `docs/README.md` (spuštění, testy), `docs/ARCHITECTURE.md`, `docs/ADR.md` (ADR-001 skautIS simulace a auth tok, ADR-002 struktura repa, ADR-003 UUID strategie), `docs/RTM.md` (mapování `US-F1.1`/`US-F1.2` → backend, frontend, testy).

## Pevná pravidla

- **Všechny identifikátory jsou UUID** (`format: uuid`, `Uuid(as_uuid=True)`, default `uuid4`) — nikdy integer, v DB modelech i API.
- Chybové stavy výhradně dle kontraktu (stavové kódy + kódy `ErrorCode` z `openAPI.yaml`); překročení kapacity je vždy `409 Conflict` (v tomto řezu kapacity nejsou, drž konvenci).
- Žádná citlivá data v logách. `ruff` bez chyb.
- Neměň obsah specifikací. „Full API spec“ smí obsahovat jen doslovné cesty z kontraktu. Could (US-X.1, US-X.2) se neimplementují.

## Přijetí řezu (PŘIJETÍ dle plánu)

Nastartování v Dockeru, funkční `/health` a testovací endpointy, přihlášení přes skautIS mock — a: (1) všechny testy procházejí, (2) všech 8 endpointů odpovídá kontraktu, (3) přihlašovací obrazovka v češtině a přístupná, (4) dokumentace včetně RTM doplněna.

---

# ZÁVAZNÝ DODACÍ MANIFEST (poslední slovo má tento blok — porušení čehokoli z něj = zamítnutí zakázky)

## A. Seznam endpointů — KOPIRUJ TYTO ŘÁDKY ZNAK PO ZNAKU do PRD, systémového designu, task listu i kódu. Přesná jména segmentů: `skautis-mock` (s pomlčkou, nikoli `skautis` či `mock-users`), `login-as`, `bulk-users`.

```
GET  /api/v1/health
POST /api/v1/test/reset
POST /api/v1/test/login-as
POST /api/v1/test/bulk-users
GET  /api/v1/auth/skautis-mock/persons
POST /api/v1/auth/skautis-mock/login
POST /api/v1/auth/logout
GET  /api/v1/auth/me
```

Přesně těchto 8. Žádný další endpoint. ZAKÁZANÉ tvary (zamítnuty v předchozích řízeních): `/auth/skautis/mock-users`, `/auth/skautis/login`, `/auth/skautis/logout`, **`/test-tools/*` (testovací endpointy jsou VŽDY pod `/test/`, nikdy pod `/test-tools/`)**. Endpoint `POST /api/v1/test/login-as` MUSÍ existovat (tělo: `{ personId: uuid }`, vytvoří session pro testovací osobu, jen při APP_ENV=test) — jeho absence znamená automatické zamítnutí.

## B. Povinné soubory, které MUSÍ existovat ve finálním repozitáři (Engineer je vytvoří, PM je vylistuje v Requirement Pool jako P0):

```
docker-compose.yml                 (services: backend 8080, frontend 3000, db PostgreSQL 16+)
Dockerfile.backend                 (v kořenu projektu)
Dockerfile.frontend                (v kořenu projektu)
backend/app/seed.py nebo ekvivalent  (seed: výchozí akce UUID 11111111-1111-4111-8111-111111111111, mock osoby skautISu)
requirements.txt                   (V KOŘENU PROJEKTU skaut_registrace_mvp/, KOMPLETNÍ, viz sekce C)
frontend/package.json              (POVINNÝ: Vite + React 18 + TypeScript + axios/fetch, scripts dev/build/test — bez něj nelze frontend zbuildit a docker compose up --build SELŽE — v předchozím řízení zamítnuto)
frontend/index.html
frontend/vite.config.ts
docs/README.md                     (spuštění docker compose up --build, spuštění testů)
docs/ARCHITECTURE.md
docs/ADR.md                        (ADR-001 skautIS simulace, ADR-002 struktura repa, ADR-003 UUID)
docs/RTM.md                        (US-F1.1, US-F1.2 → soubory backendu/frontendu/testů)
```

## C. `requirements.txt` musí obsahovat PŘESNĚ tyto balíčky (bez nich testy nespustíš — v předchozím řízení zamítnuto):

```
fastapi
uvicorn
sqlalchemy[asyncio]
aiosqlite
greenlet
pydantic
pydantic-settings
httpx
pytest
pytest-asyncio
```

Konfigurace pytest: `asyncio_mode = auto` v `pytest.ini`/`pyproject.toml` (async testy a async fixture pak projdou bez závisání).

## D. Testy

- **Testy NIKDY nepoužívají PostgreSQL ani psycopg2** — výhradně in-memory SQLite přes `sqlite+aiosqlite:///:memory:` a dependency override `get_db` (v předchozím řízení zamítnuto: testy padaly na psycopg2 bez běžící DB). PostgreSQL jen v docker-compose pro produkční/provozní běh.
- Běh: `python -m pytest backend/tests/ -q` z kořene repozitáře `skaut_registrace_mvp/`, musí skončit kódem 0, ŽÁDNÝ test nesmí zavísat (hang). Nepoužívej blokující volání v async kontextu; `httpx.AsyncClient(ASGITransport)`.
- `requirements.txt` v kořenu projektu musí obsahovat vše potřebné včetně `aiosqlite`, `greenlet`, `pytest-asyncio`; konfigurace `asyncio_mode = auto` v `pytest.ini`/`pyproject.toml`.
- Minimální pokrytí: health, reset, login-as, bulk-users, persons, login OK, login 401, logout, me bez tokenu 401.

## E. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-1 slice: 8 endpointů z kontraktu (sekce A) — PŘÍBĚHY: US-F1.1, US-F1.2 — ENDPOINTY: přesný seznam ze sekce A — PŘIJETÍ: testy kód 0, endpointy dle kontraktu — RIZIKA: záměna názvů cest (skautis vs skautis-mock)
P0,MILESTONE-1 slice: infrastruktura Docker + seed — PŘÍBĚHY: US-F1.1 — ENDPOINTY: /api/v1/health — PŘIJETÍ: docker compose up --build nastartuje, seed vytvoří akci 11111111-1111-4111-8111-111111111111 — RIZIKA: chybějící Dockerfile/seed
P0,MILESTONE-1 slice: dokumentace — PŘÍBĚHY: US-F1.1, US-F1.2 — ENDPOINTY: všechny ze sekce A — PŘIJETÍ: docs/README, ARCHITECTURE, ADR, RTM existují — RIZIKA: chybějící RTM
P1,MILESTONE-7: kompletní uživatelská dokumentace — PŘÍBĚHY: všechny — ENDPOINTY: — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-8: QA kontrola pokrytí — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-9: release balení — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
```

Tento manifest má přednost před čímkoli výše. Pokud by cokoli kolidovalo, dodrž manifest.
