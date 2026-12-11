# SLICE-3 / MILESTONE-3: Registrace na akci a identifikační kódy

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (obsahuje MILESTONE-1: auth/health/test endpointy a MILESTONE-2: CRUD akcí). Implementuj **pouze tento vertikální řez**: registrace účastníka na akci a identifikační kódy — příběhy `US-F2.1`, `US-F2.2`, `US-F2.4`, `US-F2.5`, `US-F3.1`, `US-F3.2`. Skupinové endpointy (`/groups*`) a harmonogram patří do pozdějších řezů — NEIMPLEMENTUJ je. Specifikace `user-stories.md` a `openAPI.yaml` (závazný API kontrakt) jsou připojeny na konci tohoto zadání.

## Název projektu (PEVNĚ daný)

Název projektu je výhradně **`skaut_registrace_mvp`**.

## INKREMENTÁLNÍ PRAVIDLO (nejdůležitější)

Projekt už obsahuje řezy MILESTONE-1 a MILESTONE-2 — ty MUSÍ zůstat funkční beze změny:

```
GET  /api/v1/health
POST /api/v1/test/reset
POST /api/v1/test/login-as
POST /api/v1/test/bulk-users
GET  /api/v1/auth/skautis-mock/persons
POST /api/v1/auth/skautis-mock/login
POST /api/v1/auth/logout
GET  /api/v1/auth/me
GET   /api/v1/events
POST  /api/v1/events
GET   /api/v1/events/{eventId}
PATCH /api/v1/events/{eventId}
```

Všechny soubory, endpointy, modely, testy a dokumenty zachovej (rozšiřuj, nikdy nemaž ani nepřejmenovávej). ZAKÁZÁNO vytvářet „compatibility" či „status" endpointy místo skutečné funkce.

## Kontrolní seznam NOVÝCH endpointů (přesně těchto 3 operací, doslovné cesty z `openAPI.yaml`)

1. `POST /api/v1/events/{eventId}/registrations` — registrace na akci (US-F2.1, F2.2, F2.5); tělo: `{ role, groupCode|null, data }`; pořadí kontrol přesně dle kontraktu: `VALIDATION_ERROR` (422), `REGISTRATION_CLOSED` (409), `ROLE_NOT_OPEN` (409), `ALREADY_REGISTERED` (409), `EVENT_FULL` (409); nezletilý bez groupCode → `201` se `status=awaiting_group`; odpověď `Registration` s kódem; 401/404/409/422
2. `GET /api/v1/events/{eventId}/registrations/me` — vlastní registrace včetně identifikačního kódu (US-F3.2); 200/401/404
3. `PATCH /api/v1/events/{eventId}/registrations/me` — úprava vlastních údajů (US-F2.4); 200/401/404/422

Žádné další endpointy — zejména NE: `GET /registrations` (přehled pro pořadatele je MILESTONE-6), `/registrations/{registrationId}*`, `/groups*`, `/programs*`, `/exports*`.

## Identifikační kód (US-F3.1) — povinná pravidla

- Generuje se automaticky při vytvoření registrace, po přidělení se NEMĚNÍ.
- **8 znaků, velká písmena a číslice, bez zaměnitelných znaků (0/O, 1/I/L)** — tedy pouze z abecedy `ABCDEFGHJKLMNPQRSTUVWXYZ23456789`.
- Náhodný (nikoli sekvenční), unikátní v rámci celého systému (opakovat generování při kolizi).
- Kód je součástí `Registration` odpovědi a vlastní registrace (`me`).

## Rozsah řezu end-to-end

- **Backend:** model `Registration` (UUID PK, `eventId`+`userId`, `role` (BaseRole), `status` (RegistrationStatus dle kontraktu, incl. `awaiting_group`), `code` (unikátní, index), `data` (RegistrationData dle kontraktu), `groupId` null, auditní pole), schémata `Registration`, `RegistrationDataInput`, `RegistrationData` přesně dle `openAPI.yaml`; kontrola kapacity akce (US-F2.5: `capacity` vs počet aktivních registrací → 409 `EVENT_FULL`); kontrola registračního okna (`registration_start`/`registration_end` → 409 `REGISTRATION_CLOSED`); jedna registrace na osobu a akci (409 `ALREADY_REGISTERED`).
- **Frontend:** přihlášený uživatel vidí ve správě akce tlačítko „Přihlásit se“ (formulář dle role), po registraci vidí svou registraci s velkým zobrazeným kódem (US-F3.2) a může upravit vlastní údaje (US-F2.4). Česky, WCAG A/AA.
- **Testy:** rozšiř pytest sadu (in-memory SQLite, asyncio_mode=auto): úspěšná registrace 201 + formát kódu (8 znaků, bez 0/O/1/I/L), duplicitní registrace 409, uzavřené okno 409, plná kapacita 409, 404 neexistující akce, 401 bez přihlášení, vlastní registrace s kódem, PATCH vlastních údajů.
- **Dokumentace:** aktualizuj `docs/RTM.md` (US-F2.1, F2.2, F2.4, F2.5, F3.1, F3.2 → soubory), `docs/ARCHITECTURE.md`, `docs/README.md`.

## Pevná pravidla

- **Všechny identifikátory jsou UUID** — nikdy integer.
- Chybové stavy výhradně dle kontraktu (stavové kódy + `ErrorCode`); kapacita je vždy `409 Conflict`.
- Žádná citlivá data v logách. Neměň obsah specifikací. Could (US-X.1, US-X.2) se neimplementují.

## Přijetí řezu (PŘIJETÍ dle plánu)

(1) všech 12 endpointů z M1+M2 funguje beze změny, (2) 3 nové operace registrací odpovídají kontraktu včetně kódů, (3) testy procházejí z kořene projektu s kódem 0, (4) frontend umožní registraci a zobrazení kódu, (5) dokumentace a RTM aktualizovány.

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Endpointy — KOPIRUJ ZNAK PO ZNAKU. Zachovat (M1+M2, všech 12):

```
GET  /api/v1/health
POST /api/v1/test/reset
POST /api/v1/test/login-as
POST /api/v1/test/bulk-users
GET  /api/v1/auth/skautis-mock/persons
POST /api/v1/auth/skautis-mock/login
POST /api/v1/auth/logout
GET  /api/v1/auth/me
GET   /api/v1/events
POST  /api/v1/events
GET   /api/v1/events/{eventId}
PATCH /api/v1/events/{eventId}
```

Nové (M3, přesně tyto 3 operace, žádné další):

```
POST  /api/v1/events/{eventId}/registrations
GET   /api/v1/events/{eventId}/registrations/me
PATCH /api/v1/events/{eventId}/registrations/me
```

ZAKÁZANÉ tvary: `/test-tools/*`, `/compat/*`, `/seed` endpoint, `GET /registrations` (bez `me`), `/registrations/{registrationId}*`, `/groups*`, `/programs*`.

## B. Povinné soubory (zachovat existující + doplnit chybějící):

```
docker-compose.yml
Dockerfile.backend
Dockerfile.frontend
requirements.txt                    (v kořenu projektu, KOMPLETNÍ: fastapi, uvicorn, sqlalchemy[asyncio], aiosqlite, greenlet, pydantic, pydantic-settings, httpx, pytest, pytest-asyncio)
pytest.ini                          (asyncio_mode = auto)
frontend/package.json
frontend/index.html
frontend/vite.config.ts
backend/app/seed.py nebo ekvivalent
docs/README.md, docs/ARCHITECTURE.md, docs/ADR.md, docs/RTM.md
backend/tests/                      (conftest + testy M1 + M2 + NOVÉ testy registrací)
```

## C. Testy

- **Nikdy PostgreSQL/psycopg2/asyncpg v testech** — výhradně `sqlite+aiosqlite:///:memory:` + dependency override `get_db`.
- `python -m pytest backend/tests/ -q` z kořene projektu, návratový kód 0, žádný test nezavísá.
- `asyncio_mode = auto` v pytest.ini.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-3 slice: registrace na akci (POST) s kontrolami dle kontraktu — PŘÍBĚHY: US-F2.1, US-F2.2, US-F2.5 — ENDPOINTY: POST /api/v1/events/{eventId}/registrations — PŘIJETÍ: 201/409/422 dle kontraktu — RIZIKA: špatné pořadí kontrol
P0,MILESTONE-3 slice: identifikační kódy (8 znaků, bez 0/O/1/I/L, unikátní) — PŘÍBĚHY: US-F3.1, US-F3.2 — ENDPOINTY: POST /api/v1/events/{eventId}/registrations, GET /api/v1/events/{eventId}/registrations/me — PŘIJETÍ: kód v odpovědi i v me, formát dle AK — RIZIKA: sekvenční či měnitelný kód
P0,MILESTONE-3 slice: vlastní registrace a úprava údajů — PŘÍBĚHY: US-F3.2, US-F2.4 — ENDPOINTY: GET/PATCH /api/v1/events/{eventId}/registrations/me — PŘIJETÍ: zobrazení a editace — RIZIKA: —
P0,MILESTONE-3 slice: zachování řezů M1+M2 beze změny — PŘÍBĚHY: US-F1.1, US-F1.2 — ENDPOINTY: všech 12 ze sekce A — PŘIJETÍ: vše funguje — RIZIKA: regrese
P0,MILESTONE-3 slice: frontend registrace + zobrazení kódu — PŘÍBĚHY: US-F2.1, US-F3.2 — ENDPOINTY: POST registrations, GET me — PŘIJETÍ: obrazovky v češtině — RIZIKA: —
P0,MILESTONE-3 slice: testy a dokumentace — PŘÍBĚHY: US-F2.1–F3.2 — ENDPOINTY: všechny — PŘIJETÍ: pytest kód 0, RTM aktualizováno — RIZIKA: nekompletní requirements
P1,MILESTONE-4: skupinové endpointy — PŘÍBĚHY: US-F4.1–F4.4 — ENDPOINTY: /groups* — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-7: kompletní uživatelská dokumentace — PŘÍBĚHY: všechny — ENDPOINTY: — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-8: QA kontrola pokrytí — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-9: release balení — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
```

Tento manifest má přednost před čímkoli výše.
