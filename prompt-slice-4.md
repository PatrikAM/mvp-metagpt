# SLICE-4 / MILESTONE-4: Skupiny

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (obsahuje MILESTONE-1: auth/health/test, MILESTONE-2: CRUD akcí, MILESTONE-3: registrace na akci a identifikační kódy). Implementuj **pouze tento vertikální řez**: skupiny — příběhy `US-F4.1`, `US-F4.2`, `US-F4.3`, `US-F4.4` (vedoucí založí skupinu, členové se připojí kódem, vedoucí/pořadatel vidí detail a členy, odebrání člena). Programy (`/programs*`), přehled registrací a exporty patří do pozdějších řezů — NEIMPLEMENTUJ je. Specifikace `user-stories.md` a `openAPI.yaml` (závazný API kontrakt) jsou připojeny na konci tohoto zadání.

## Název projektu (PEVNĚ daný)

Název projektu je výhradně **`skaut_registrace_mvp`**.

## INKREMENTÁLNÍ PRAVIDLO (nejdůležitější)

Projekt už obsahuje řezy MILESTONE-1 až MILESTONE-3 — ty MUSÍ zůstat funkční beze změny:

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
```

Všechny soubory, endpointy, modely, testy a dokumenty zachovej (rozšiřuj, nikdy nemaž ani nepřejmenovávej). ZAKÁZÁNO vytvářet „compatibility" či „status" endpointy místo skutečné funkce.

## Kontrolní seznam NOVÝCH endpointů (přesně těchto 4 operací, doslovné cesty z `openAPI.yaml`)

1. `POST /api/v1/events/{eventId}/groups` — založení skupiny vedoucím (US-F4.1); tělo `{ name }` (1–100 znaků); volající musí mít na akci registraci s rolí `group_leader` a být zletilý (jinak 403/409); odpověď `201` s `GroupDetail` včetně 6znakového `joinCode`; 401/403/404/409/422
2. `POST /api/v1/events/{eventId}/groups/join` — připojení do skupiny kódem (US-F4.2, F5.1); tělo `{ code }`; kód se porovnává **bez ohledu na velikost písmen a s oříznutím mezer**; odpověď `200` s vlastní `Registration` (skupina přiřazena, `status` z `awaiting_group` na `completed`, `blockingReasons` vyprázdněny); 401/404 (neexistující/kód neodpovídá žádné skupině akce → 404)/409 (`GROUP_FULL` při naplněné kapacitě skupiny, již členem jiné skupiny)
3. `GET /api/v1/events/{eventId}/groups/{groupId}` — detail skupiny se členy (US-F4.3); vidí vedoucí skupiny, pořadatel, admin (ostatní 403); `GroupDetail` se seznamem `GroupMember` (registrationId, code, jméno, věk, isMinor, isLeader); 401/403/404
4. `DELETE /api/v1/events/{eventId}/groups/{groupId}/members/{registrationId}` — odebrání člena (US-F4.3, F5.1); smí vedoucí skupiny, pořadatel, admin; vedoucího skupiny nelze odebrat (409); nezletilý po odebrání přejde zpět na `status=awaiting_group` s `blockingReasons=["MINOR_REQUIRES_GROUP"]`; odpověď `204`; 401/403/404/409

Žádné další endpointy — zejména NE: `GET /events/{eventId}/groups` (seznam skupin je pozdější řez s F8.2), `/registrations` (seznam je M6), `/programs*`, `/exports*`, `/test-tools/*`, `/compat/*`, `/seed`.

## Join code skupiny (US-F4.1) — povinná pravdila

- **6 znaků, velká písmena a číslice, bez zaměnitelných znaků (0/O, 1/I/L)** — generuj výhradně z abecedy `ABCDEFGHJKMNPQRSTUVWXYZ23456789` (kontrakt `GroupJoinCode`: pattern `^[A-HJKMNP-Z2-9]{6}$`).
- Náhodný (nikoli sekvenční), unikátní v rámci celého systému; po přidělení se NEMĚNÍ.
- Generuje se automaticky při založení skupiny; vrací se vedoucímu v odpovědi `GroupDetail`.

## Rozsah řezu end-to-end

- **Backend:** model `Group` (UUID PK, `eventId`, `name`, `joinCode` (unikátní), `leaderRegistrationId` → registrace vedoucího), propojení `Registration.groupId`; kapacita skupiny = `maxGroupSize` akce (včetně vedoucího; pokud akce nemá limit, bez limitu); členství: po připojení `Registration.groupId = skupina`, `status` `awaiting_group` → `completed`; počítadlo `memberCount` včetně vedoucího.
- **Aktualizace registrací (M3 → M4 integrace):** `POST /events/{eventId}/registrations` s vyplněným `groupCode` už **NEvrací vždy 409 GROUP_CODE_INVALID** — nyní kód validuj proti skupinám akce: neexistující kód → `409 GROUP_CODE_INVALID`, naplněná skupina → `409 GROUP_FULL`; platný kód → přímé přiřazení do skupiny (nezletilý i dospělý, `status=completed`). Kontrolní pořadí dle kontraktu: VALIDATION_ERROR, REGISTRATION_CLOSED, ROLE_NOT_OPEN, ALREADY_REGISTERED, LEADER_MUST_BE_ADULT, GROUP_CODE_INVALID, GROUP_FULL, EVENT_FULL. Vedoucí (group_leader) zakládá skupinu až po registraci, ale může se rovnou registrovat s kódem existující skupiny.
- **Frontend:** vedoucí vidí po registraci tlačítko „Založit skupinu“ (název → zobrazí se velký join kód); účastník s `awaiting_group` vidí formulář „Připojit se ke skupině“ (kód); po připojení se stav aktualizuje. Vedoucí/pořadatel vidí detail skupiny se seznamem členů a tlačítkem „Odebrat“. Česky, WCAG A/AA.
- **Testy:** rozšiř pytest sadu (in-memory SQLite, asyncio_mode=auto): založení skupiny 201 + formát join kódu (6 znaků, bez 0/O/1/I/L), duplicitní jméno skupiny v akci 409, připojení kódem 200 (case-insensitive, trim), GROUP_FULL 409, neplatný kód 404, detail skupiny s členy (vedoucí ano, cizí 403), odebrání člena 204 → nezletilý awaiting_group, odebrání vedoucího 409, registrace s platným groupCode → completed, registrace s neplatným groupCode → 409, 401 bez přihlášení.
- **Dokumentace:** aktualizuj `docs/RTM.md` (US-F4.1–F4.4 → soubory), `docs/ARCHITECTURE.md`, `docs/README.md`.

## Pevná pravidla

- **Všechny identifikátory jsou UUID** — nikdy integer.
- Chybové stavy výhradně dle kontraktu (stavové kódy + `ErrorCode`); kapacita je vždy `409 Conflict`.
- Žádná citlivá data v logách. Neměň obsah specifikací. Could (US-X.1, US-X.2) se neimplementují.

## Přijetí řezu (PŘIJETÍ dle plánu)

(1) všech 15 endpointů z M1–M3 funguje beze změny, (2) 4 nové operace skupin odpovídají kontraktu včetně join kódů, (3) testy procházejí z kořene projektu s kódem 0, (4) frontend umožní založení skupiny, připojení kódem a správu členů, (5) dokumentace a RTM aktualizovány.

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Endpointy — KOPIRUJ ZNAK PO ZNAKU. Zachovat (M1–M3, všech 15):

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
```

Nové (M4, přesně tyto 4 operace, žádné další):

```
POST   /api/v1/events/{eventId}/groups
POST   /api/v1/events/{eventId}/groups/join
GET    /api/v1/events/{eventId}/groups/{groupId}
DELETE /api/v1/events/{eventId}/groups/{groupId}/members/{registrationId}
```

ZAKÁZANÉ tvary: `GET /events/{eventId}/groups` (seznam), `/groups*` mimo uvedené cesty, `/registrations` seznam, `/programs*`, `/test-tools/*`, `/compat/*`, `/seed` endpoint.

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
backend/tests/                      (conftest + testy M1 + M2 + M3 + NOVÉ testy skupin)
```

## C. Testy

- **Nikdy PostgreSQL/psycopg2/asyncpg v testech** — výhradně `sqlite+aiosqlite:///:memory:` + dependency override `get_db`.
- `python -m pytest backend/tests/ -q` z kořene projektu, návratový kód 0, žádný test nezavísá.
- `asyncio_mode = auto` v pytest.ini.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-4 slice: založení skupiny vedoucím s join kódem (6 znaků) — PŘÍBĚHY: US-F4.1 — ENDPOINTY: POST /api/v1/events/{eventId}/groups — PŘIJETÍ: 201 GroupDetail s joinCode; 409 duplicity; 403 nezletilý vedoucí — RIZIKA: sekvenční či měnitelný kód
P0,MILESTONE-4 slice: připojení do skupiny kódem (case-insensitive, trim) — PŘÍBĚHY: US-F4.2, US-F5.1 — ENDPOINTY: POST /api/v1/events/{eventId}/groups/join — PŘIJETÍ: 200 s Registration (awaiting_group→completed); 404 neznámý kód; 409 GROUP_FULL — RIZIKA: špatné porovnání kódu
P0,MILESTONE-4 slice: detail skupiny se členy a odebrání člena — PŘÍBĚHY: US-F4.3, US-F4.4 — ENDPOINTY: GET/DELETE /api/v1/events/{eventId}/groups/{groupId}(/members/{registrationId}) — PŘIJETÍ: GroupMember seznam; 204 odebrání; nezletilý zpět awaiting_group; vedoucí nelze odebrat — RIZIKA: chybějící 403 pro cizí uživatele
P0,MILESTONE-4 slice: registrace s groupCode přiřadí skupinu (integrace M3+M4) — PŘÍBĚHY: US-F2.2, US-F4.2 — ENDPOINTY: POST /api/v1/events/{eventId}/registrations — PŘIJETÍ: GROUP_CODE_INVALID/GROUP_FULL dle kontraktu — RIZIKA: regrese M3 kontrol
P0,MILESTONE-4 slice: zachování řezů M1–M3 beze změny — PŘÍBĚHY: US-F1.1–F3.2 — ENDPOINTY: všech 15 ze sekce A — PŘIJETÍ: vše funguje — RIZIKA: regrese
P0,MILESTONE-4 slice: frontend skupin (založení, join, detail, odebrání) — PŘÍBĚHY: US-F4.1–F4.3 — ENDPOINTY: groups operace — PŘIJETÍ: obrazovky v češtině — RIZIKA: —
P0,MILESTONE-4 slice: testy a dokumentace — PŘÍBĚHY: US-F4.1–F4.4 — ENDPOINTY: všechny — PŘIJETÍ: pytest kód 0, RTM aktualizováno — RIZIKA: nekompletní requirements
P1,MILESTONE-5: harmonogram a programy — PŘÍBĚHY: US-F7.x — ENDPOINTY: /programs* — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-6: přehled registrací, exporty a audit — PŘÍBĚHY: US-F8.x — ENDPOINTY: /registrations, /exports* — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-7: kompletní uživatelská dokumentace — PŘÍBĚHY: všechny — ENDPOINTY: — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-8: QA kontrola pokrytí — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-9: release balení — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
```

Tento manifest má přednost před čímkoli výše.
