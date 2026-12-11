# SLICE-6 / MILESTONE-6: Přehled registrací, exporty a audit

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (obsahuje MILESTONE-1: auth/health/test, MILESTONE-2: CRUD akcí, MILESTONE-3: registrace a kódy, MILESTONE-4: skupiny, MILESTONE-5: programy a harmonogram). Implementuj **pouze tento vertikální řez**: přehled registrací, exporty a audit — příběhy `US-F8.1`, `US-F8.2`, `US-F8.3`, `US-F8.4`, `US-F8.5`, `US-F9.1`, `US-F9.2`. Kompletní uživatelská dokumentace a release patří do pozdějších řezů — NEIMPLEMENTUJ je. Specifikace `user-stories.md` a `openAPI.yaml` (závazný API kontrakt) jsou připojeny na konci tohoto zadání.

## Název projektu (PEVNĚ daný)

Název projektu je výhradně **`skaut_registrace_mvp`**.

## INKREMENTÁLNÍ PRAVIDLO (nejdůležitější)

Projekt už obsahuje řezy MILESTONE-1 až MILESTONE-5 — ty MUSÍ zůstat funkční beze změny:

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
POST  /api/v1/events/{eventId}/registrations
GET   /api/v1/events/{eventId}/registrations/me
PATCH /api/v1/events/{eventId}/registrations/me
GET   /api/v1/events/{eventId}/registrations/me/schedule
POST   /api/v1/events/{eventId}/groups
POST   /api/v1/events/{eventId}/groups/join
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
```

Všechny soubory, endpointy, modely, testy a dokumenty zachovej (rozšiřuj, nikdy nemaž ani nepřejmenovávej). ZAKÁZÁNO vytvářet „compatibility" či „status" endpointy místo skutečné funkce.

## Kontrolní seznam NOVÝCH endpointů (přesně těchto 5 operací, doslovné cesty z `openAPI.yaml`)

1. `GET /api/v1/events/{eventId}/registrations` — přehled registrací (US-F8.2); **jen zdravotník (medic), pořadatel a admin** (ostatní 403); filtry: `role` (více hodnot), `groupId` (UUID nebo `none` pro bez skupiny), `status` (completed|awaiting_group), `minorWithoutGroup` (boolean), `q` (hledání v jméně, příjmení, e-mailu a kódu; bez ohledu na velikost písmen a diakritiku), `sort` (lastName|-lastName|createdAt|-createdAt, výchozí lastName), `page`, `pageSize` (max 200); odpověď `PageMeta` + `{ items: [RegistrationListItem] }`; 401/403/404
2. `GET /api/v1/events/{eventId}/groups` — seznam skupin akce (US-F8.2, doplatek z M4); pro členy/vedoucí/pořadatele/admina; odpověď `{ items: [Group] }` řazené podle name; 401/403/404
3. `GET /api/v1/events/{eventId}/exports/columns` — sloupce, které smí volající exportovat (US-F8.4); odpověď `{ items: [{ key: ExportColumn, category: DataCategory, label }] }`; zdravotník navíc vidí health/diet sloupce; 401/403/404
4. `POST /api/v1/events/{eventId}/exports` — export do CSV (US-F8.4); tělo `{ columns: [ExportColumn] (unikátní, min 1), filters: RegistrationFilters? }`; odpověď `text/csv`: UTF-8 **s BOM**, oddělovač čárka, hlavička = klíče sloupců, data filtrů odpovídají GET /registrations; hlavička `Content-Disposition: attachment; filename="export-<eventId>-<YYYYMMDD-HHmmss>.csv"`; prázdný columns → 422 `NO_COLUMNS_SELECTED`; zakázaný sloupec pro roli → 403; záznam do audit logu `export.created`; 401/403/404/422
5. `GET /api/v1/events/{eventId}/audit-log` — historie operací, od nejnovější (US-F9.1, F9.2); **jen pořadatel a admin**; filtry: `action` (více hodnot z AuditAction), `actorUserId`, `targetRegistrationId`, `from`, `to`, `page`, `pageSize`; odpověď `PageMeta` + `{ items: [AuditLogEntry] }`; 401/403/404

Žádné další endpointy — zejména NE: uživatelská dokumentace jako endpointy, `/release/*`, `/compat/*`, `/test-tools/*`.

## Rozsah řezu end-to-end

- **Audit log (US-F9.1):** nový model `AuditLog` (UUID PK, `eventId`, `at`, `actorUserId`, `action` (AuditAction: registration.created, registration.updated, registration.roles_changed, group.created, group.member_joined, group.member_removed, program.signed_up, program.signed_out, export.created), `targetType` (registration|group|program|export), `targetId`, `targetRegistrationId` nullable, `details` JSON — **nikdy neobsahuje hodnoty polí, jen jejich názvy** — např. `{"changedFields": [...]}`). Zapoj záznamy do EXISTUJÍCích zápisových operací (registrace vytvoření/úprava, skupiny založení/připojení/odebrání, programy přihlášení/odhlášení) — aditivně, beze změny jejich odpovědí.
- **Registrace přehled (US-F8.2):** `RegistrationListItem` (id, code, roles, status, groupId, groupName, ageAtEventStart, isMinor, visibleCategories, data). `visibleCategories` dle role volajícího: pořadatel/admin vidí basic+contact; zdravotník navíc health+diet. `data` obsahuje jen kategorie, které volající smí vidět.
- **Export (US-F8.4):** CSV generování na serveru (Python `csv` modul, UTF-8 s BOM `\ufeff`); ExportColumn enum: code, firstName, lastName, birthDate, ageAtEventStart, roles, status, groupName, email, phone, healthConditions, allergies, medications, dietRestrictions, dietNote; health/diet sloupce jen pro zdravotníka/admina.
- **Frontend:** přehled registrací s filtry a stránkováním (pořadatel/zdravotník), exportní dialog (výběr sloupců, stažení CSV), audit log obrazovka (pořadatel/admin), seznam skupin. Česky, WCAG A/AA.
- **Testy:** rozšiř pytest sadu (in-memory SQLite, asyncio_mode=auto): GET /registrations jen pro medic/pořadatele/admina (403 pro ostatní), filtry role/groupId=none/status/minorWithoutGroup/q (včetně diakritiky, např. hledání "novak" najde "Novák"), sort lastName/createdAt, stránkování PageMeta, GET /groups seznam, exports/columns dle role, export CSV obsah + BOM + hlavička Content-Disposition, NO_COLUMNS_SELECTED 422, zakázaný sloupec 403, audit-log jen pořadatel/admin, záznamy vznikají při registraci/připojení do skupiny/přihlášení na program/exportu, filtry audit logu, details neobsahuje hodnoty polí.
- **Dokumentace:** aktualizuj `docs/RTM.md` (US-F8.1–F9.2 → soubory), `docs/ARCHITECTURE.md`, `docs/README.md`.

## Pevná pravidla

- **Všechny identifikátory jsou UUID** — nikdy integer.
- Chybové stavy výhradně dle kontraktu (stavové kódy + `ErrorCode`); `NO_COLUMNS_SELECTED` je 422.
- Žádná citlivá data v logách; audit details nikdy neobsahuje hodnoty polí. Neměň obsah specifikací. Could (US-X.1, US-X.2) se neimplementují.

## Přijetí řezu (PŘIJETÍ dle plánu)

(1) všech 29 endpointů z M1–M5 funguje beze změny, (2) 5 nových operací odpovídá kontraktu včetně filtrů a rolí přístupu, (3) audit záznamy vznikají u všech zápisových operací, (4) CSV export je UTF-8 s BOM s hlavičkou, (5) testy procházejí z kořene projektu s kódem 0, (6) dokumentace a RTM aktualizovány.

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Endpointy — KOPIRUJ ZNAK PO ZNAKU. Zachovat (M1–M5, všech 29):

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
POST  /api/v1/events/{eventId}/registrations
GET   /api/v1/events/{eventId}/registrations/me
PATCH /api/v1/events/{eventId}/registrations/me
GET   /api/v1/events/{eventId}/registrations/me/schedule
POST   /api/v1/events/{eventId}/groups
POST   /api/v1/events/{eventId}/groups/join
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
```

Nové (M6, přesně tyto 5 operací, žádné další):

```
GET  /api/v1/events/{eventId}/registrations
GET  /api/v1/events/{eventId}/groups
GET  /api/v1/events/{eventId}/exports/columns
POST /api/v1/events/{eventId}/exports
GET  /api/v1/events/{eventId}/audit-log
```

Pozor: `GET /api/v1/events/{eventId}/registrations` je Nový endpoint (doplňuje existující POST na stejné cestě). ZAKÁZANÉ tvary: `/exports/*` jiné cesty, `/audit`, `/release/*`, `/compat/*`, `/seed` endpoint.

## B. Povinné soubory (zachovat existující + doplnit chybějící):

```
docker-compose.yml
Dockerfile.backend
Dockerfile.frontend
requirements.txt                    (v kořenu projektu, KOMPLETNÍ: fastapi, uvicorn, sqlalchemy[asyncio], aiosqlite, greenlet, pydantic, pydantic-settings, httpx, pytest, pytest-asyncio, email-validator)
pytest.ini                          (asyncio_mode = auto)
frontend/package.json
frontend/index.html
frontend/vite.config.ts
backend/app/seed.py nebo ekvivalent
docs/README.md, docs/ARCHITECTURE.md, docs/ADR.md, docs/RTM.md
backend/tests/                      (conftest + testy M1 + M2 + M3 + M4 + M5 + NOVÉ testy M6)
```

## C. Testy

- **Nikdy PostgreSQL/psycopg2/asyncpg v testech** — výhradně `sqlite+aiosqlite:///:memory:` + dependency override `get_db`.
- `python -m pytest backend/tests/ -q` z kořene projektu, návratový kód 0, žádný test nezavísá.
- `asyncio_mode = auto` v pytest.ini.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-6 slice: přehled registrací s filtry a stránkováním — PŘÍBĚHY: US-F8.1, US-F8.2, US-F8.3 — ENDPOINTY: GET /api/v1/events/{eventId}/registrations — PŘIJETÍ: 200 s PageMeta; 403 pro ne-poradatele/medic/admina; filtry role/groupId=none/status/minorWithoutGroup/q bez diakritiky — RIZIKA: únik zdravotních údajů
P0,MILESTONE-6 slice: seznam skupin akce — PŘÍBĚHY: US-F8.2 — ENDPOINTY: GET /api/v1/events/{eventId}/groups — PŘIJETÍ: 200 seřazené dle name — RIZIKA: —
P0,MILESTONE-6 slice: export CSV s výběrem sloupců — PŘÍBĚHY: US-F8.4 — ENDPOINTY: GET .../exports/columns, POST .../exports — PŘIJETÍ: UTF-8 BOM, čárka, hlavička Content-Disposition; NO_COLUMNS_SELECTED 422; health/diet jen zdravotník/admin — RIZIKA: špatné kódování
P0,MILESTONE-6 slice: audit log — PŘÍBĚHY: US-F9.1, US-F9.2 — ENDPOINTY: GET /api/v1/events/{eventId}/audit-log — PŘIJETÍ: jen pořadatel/admin; od nejnovější; details bez hodnot polí — RIZIKA: ukládání hodnot polí
P0,MILESTONE-6 slice: audit záznamy u zápisových operací — PŘÍBĚHY: US-F9.1 — ENDPOINTY: existující POST/PATCH/DELETE — PŘIJETÍ: záznamy registration.created/updated, group.created/member_joined/member_removed, program.signed_up/signed_out, export.created — RIZIKA: regrese M1–M5
P0,MILESTONE-6 slice: zachování řezů M1–M5 beze změny — PŘÍBĚHY: US-F1.1–F7.6 — ENDPOINTY: všech 29 ze sekce A — PŘIJETÍ: vše funguje — RIZIKA: regrese
P0,MILESTONE-6 slice: frontend přehledů a exportu — PŘÍBĚHY: US-F8.1–F8.4, US-F9.1 — ENDPOINTY: nové operace — PŘIJETÍ: obrazovky v češtině — RIZIKA: —
P0,MILESTONE-6 slice: testy a dokumentace — PŘÍBĚHY: US-F8.x, US-F9.x — ENDPOINTY: všechny — PŘIJETÍ: pytest kód 0, RTM aktualizováno — RIZIKA: nekompletní requirements
P1,MILESTONE-7: kompletní uživatelská dokumentace — PŘÍBĚHY: všechny — ENDPOINTY: — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-8: QA kontrola pokrytí — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-9: release balení — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
```

Tento manifest má přednost před čímkoli výše.
