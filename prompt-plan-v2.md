Tvým úkolem je připravit **pouze plán** (žádnou implementaci) MVP registračního systému akcí pro organizaci Junák – český skaut, z. s.

Plán bude realizován **krok za krokem**: každý řez i každý milník bude implementován samostatným během týmu, s pauzou a schválením mezi kroky. Proto musí plán definovat **kompletní sekvenci kroků předem** — co bude v kterém kroku dodáno a co musí být splněno pro jeho přijetí.

## 0. Název projektu (PEVNĚ daný)

Název projektu (pole „Project Name“ v PRD i adresář) je výhradně **`skaut_registrace_mvp`** — přesně tento řetězec, nic jiného.

## 1. Závazné vstupní dokumenty

Jediným zdrojem pravdy jsou dva níže připojené dokumenty (oddělené značkou `=== <název> ===`):

1. `user-stories.md` – slovník pojmů, role, uživatelské příběhy US-F1.1 až US-F9.2 s akceptačními kritérii a nefunkčními požadavky NFR-1 až NFR-8.
2. `openAPI.yaml` – závazný REST API kontrakt: přesné cesty, metody, JSON schémata, stavové kódy a chybové kódy `ErrorCode`.

Přečti oba dokumenty **celé** a řiď se výhradně jimi. Nic z nich nesmí ve výsledném plánu chybět.

## 2. Technické závazky (neměnné)

- Backend: Python 3.11+, FastAPI, SQLAlchemy/SQLModel, Pydantic v2, Alembic, PostgreSQL 16+ (transakční zamykání kapacity), API na `http://localhost:8080/api/v1`.
- Frontend: React 18+, TypeScript, Vite, TailwindCSS, UI kompletně v češtině, responzivní, WCAG A/AA.
- Spuštění jedním příkazem `docker compose up --build` (backend port 8080, frontend port 3000, seed ukázkových dat).
- Při `APP_ENV=test` endpointy `/health`, `/test/reset`, `/test/login-as`, `/test/bulk-users` a fixní UUID výchozí akce `11111111-1111-4111-8111-111111111111`.
- Rozsah: všechny příběhy **Must** (22) a **Should** (7) z `user-stories.md`, 100 % endpointů z `openAPI.yaml`. Příběhy **Could** (US-X.1, US-X.2) se neimplementují.
- Bezpečnost: RBAC a pravidlo nezletilých vždy na serveru, ochrana proti SQL injection/XSS, žádná citlivá data v logách.

## 3. Struktura plánu (výstup této fáze — dodrž přesně toto pořadí sekcí)

### 3.1 Milníky projektu — formát položek Requirement Pool (NEJDŮLEŽITĚJŠÍ SEKCE)

Sekce **„Requirement Pool"** musí obsahovat **jednu položku pro každý milník** — toto je závazná sekvence kroků pro všechny následné běhy. Každá položka má tvar:

`['P0', 'MILESTONE-k: [typ] název — PŘÍBĚHY: US-Fx.y, US-Fx.y … — ENDPOINTY: METHOD /path, METHOD /path … — PŘIJETÍ: kontrolovatelná kritéria — RIZIKA: hlavní riziko a mírnění']`

- **typ** je jeden z: `slice` (implementační řez), `docs` (dokumentace), `qa` (kvalita/testy), `release` (sestavení, Docker, seed).
- Sekvence začíná `MILESTONE-1: [slice]` (infrastruktura, `/health`, `/test/*`, autentizace) a končí `docs` + `qa` + `release` milníky.
- **PŘÍBĚHY**: přesná ID `US-Fx.y`; součet přes slice milníky = 100 % z 22 Must + 7 Should, bez duplicit; Could se neimplementuje. `docs`/`qa`/`release` milníky mívají PŘÍBĚHY: „—“.
- **ENDPOINTY**: přesné cesty a metody **doslova z `openAPI.yaml`**; každý endpoint právě v jednom slice milníku; součet = 100 % endpointů kontraktu včetně `/health`, `/test/reset`, `/test/login-as`, `/test/bulk-users`.
- **PŘIJETÍ**: co se bude ověřovat při přijetí milníku (např. „všechny testy zelené, endpoint X odpovídá kontraktu, UI v češtině“).
- Každý slice milník je end-to-end (backend + DB + frontend v češtině + pytest + spustitelný výsledek); žádný řez není horizontální vrstva; žádný existující soubor nesmí mezi řezy zmizet.

### 3.1.1 Uzavřené inventáře (ZAKÁZÁNO cokoli mimo tyto seznamy)

**PŘÍBĚHY** — jediné platné ID (přesně tyto 29, žádné jiné, žádné vymyšlené):

```
US-F1.1 US-F1.2
US-F2.1 US-F2.2 US-F2.3 US-F2.4 US-F2.5
US-F3.1 US-F3.2
US-F4.1 US-F4.2 US-F4.3 US-F4.4
US-F5.1 US-F5.2
US-F6.1 US-F6.2
US-F7.1 US-F7.2 US-F7.3 US-F7.4 US-F7.5 US-F7.6
US-F8.1 US-F8.2 US-F8.3 US-F8.4
US-F9.1 US-F9.2
```

**ENDPOINTY** — jediné platné cesty a metody (přesně tyto, doslova, žádné jiné, žádné vymyšlené, žádné PUT/DELETE kde není uvedeno):

```
GET  /health
POST /test/reset
POST /test/login-as
POST /test/bulk-users
POST /auth/logout
GET  /auth/me
GET  /auth/skautis-mock/persons
POST /auth/skautis-mock/login
GET  /events
POST /events
GET  /events/{eventId}
PATCH /events/{eventId}
POST /events/{eventId}/registrations
GET  /events/{eventId}/registrations
GET  /events/{eventId}/registrations/me
PATCH /events/{eventId}/registrations/me
GET  /events/{eventId}/registrations/me/schedule
GET  /events/{eventId}/registrations/{registrationId}
PUT  /events/{eventId}/registrations/{registrationId}/roles
POST /events/{eventId}/groups
GET  /events/{eventId}/groups
POST /events/{eventId}/groups/join
GET  /events/{eventId}/groups/{groupId}
DELETE /events/{eventId}/groups/{groupId}/members/{registrationId}
GET  /events/{eventId}/programs
POST /events/{eventId}/programs
GET  /events/{eventId}/programs/occupancy
GET  /events/{eventId}/programs/{programId}
PATCH /events/{eventId}/programs/{programId}
DELETE /events/{eventId}/programs/{programId}
POST /events/{eventId}/programs/{programId}/signups
GET  /events/{eventId}/programs/{programId}/signups
DELETE /events/{eventId}/programs/{programId}/signups/me
GET  /events/{eventId}/exports/columns
POST /events/{eventId}/exports
GET  /events/{eventId}/audit-log
```

Žádné platby (Could US-X.1 a US-X.2 se neimplementují), žádné `/users`, žádné PDF exporty, žádné jiné cesty.

### 3.2 Vertikální řezy `SLICE-1..N` (uvnitř implementačních milníků)

Pro každý řez přesně:

- **Název řezu**
- **Pokryté příběhy**: přesná ID `US-Fx.y` (součet přes všechny řezy = 100 % z 22 Must + 7 Should; bez duplicit; Could se neimplementuje)
- **Endpointy z `openAPI.yaml`**: přesné cesty a metody doslova z kontraktu (každý endpoint právě v jednom řezu; součet = 100 % endpointů kontraktu včetně `/health`, `/test/reset`, `/test/login-as`, `/test/bulk-users`)
- **Závislosti na předchozích řezech**
- **Hlavní rizika a mírnění**

Pravidla: každý řez je end-to-end celek (backend + DB + frontend v češtině + pytest testy + spustitelný výsledek); žádný řez není horizontální vrstva; první řez = infrastruktura, `/health`, testovací endpointy, autentizace; pořadí dle závislostí. Při přechodu mezi řezy nesmí žádný existující soubor zmizet — plán vždy uvádí „ stav kódové základny po řezu“ (seznam přibývajících souborů/modulů).

### 3.3 Dokumentační milníky

Konkrétní obsah `docs/ARCHITECTURE.md`, `docs/ADR.md` (seznam očekávaných ADR — alespoň: skautIS simulace, RBAC matice, zamykání kapacit, struktura repa, UUID strategie), `docs/RTM.md` (mapování `US-Fx.y` → backend, frontend, testy, průběžně v každém řezu), `docs/README.md` (spuštění, testy, struktura). Uveď, který milník kterou část dokumentace doplňuje a kdy je dokumentace kompletní.

### 3.4 Architektura

Přehled komponent backendu a frontendu, struktura adresářů, datový model (entity, vztahy, omezení včetně atomické kontroly kapacity a pravidla nezletilých). Všechny entity definované (včetně `Event`, `AuditLog`). Všechny identifikátory UUID (`format: uuid`).

### 3.5 Bezpečnostní rozhodnutí

Autentizace (simulace skautISu), **vyjmenovaná RBAC matice**: role (účastník, vedoucí skupiny, pořadatel, administrátor, programový tým) × kategorie údajů (`basic`/`contact`/`health`) × právo čtení/zápisu, server-side; zamykání kapacit (`SELECT … FOR UPDATE`).

### 3.6 Strategie testů

Unit + integrační pytest, cílové pokrytí ≥ 70 % řádků / 60 % větví; konkrétní plán ověření souběhu US-F7.4 (paralelní přihlášení na poslední volné místo, obsazenost nikdy nepřekročí kapacitu, přebytečné požadavky dostanou `409`). Testy spustitelné neinteraktivně z kořene projektu.

### 3.7 Otevřené otázky

Cokoli nejednoznačného ve specifikacích zapiš sem; nerozhoduj o sousledu sám.

## 4. Pevná pravidla

- Nejsi v této fázi vývojář: **nepiš žádný produkční kód, žádné testy, žádné soubory implementace**. Výstupem je plán jako strukturovaný text.
- Nikdy si nevymýšlej API: jakákoli specifikace API v plánu smí obsahovat jen doslovné cesty, metody a kódy z `openAPI.yaml`; překročení kapacity je vždy `409 Conflict`; identifikátory vždy UUID.
- Plán musí být v češtině (identifikátory `US-Fx.y`, `MILESTONE-x`, cesty a kódy chyb v původním znění ze specifikací).
