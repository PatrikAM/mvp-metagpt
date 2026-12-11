# SLICE-5 / MILESTONE-5: Programy a harmonogram

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (obsahuje MILESTONE-1: auth/health/test, MILESTONE-2: CRUD akcí, MILESTONE-3: registrace a kódy, MILESTONE-4: skupiny). Implementuj **pouze tento vertikální řez**: programy a harmonogram — příběhy `US-F7.1`, `US-F7.2`, `US-F7.3`, `US-F7.4`, `US-F7.5`, `US-F7.6`. Exports a audit-log patří do pozdějších řezů — NEIMPLEMENTUJ je. Specifikace `user-stories.md` a `openAPI.yaml` (závazný API kontrakt) jsou připojeny na konci tohoto zadání.

## Název projektu (PEVNĚ daný)

Název projektu je výhradně **`skaut_registrace_mvp`**.

## INKREMENTÁLNÍ PRAVIDLO (nejdůležitější)

Projekt už obsahuje řezy MILESTONE-1 až MILESTONE-4 — ty MUSÍ zůstat funkční beze změny:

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
POST   /api/v1/events/{eventId}/groups
POST   /api/v1/events/{eventId}/groups/join
GET    /api/v1/events/{eventId}/groups/{groupId}
DELETE /api/v1/events/{eventId}/groups/{groupId}/members/{registrationId}
```

Všechny soubory, endpointy, modely, testy a dokumenty zachovej (rozšiřuj, nikdy nemaž ani nepřejmenovávej). ZAKÁZÁNO vytvářet „compatibility" či „status" endpointy místo skutečné funkce.

## Kontrolní seznam NOVÝCH endpointů (přesně těchto 10 operací, doslovné cesty z `openAPI.yaml`)

1. `GET /api/v1/events/{eventId}/programs` — **veřejný** seznam programů řazený podle `startsAt` (US-F7.2); dotazy `from`/`to` (date-time filtry); bez přihlášení (security: []); odpověď `{ items: [Program] }`; 404 neexistující akce
2. `POST /api/v1/events/{eventId}/programs` — vytvoření programu (US-F7.1); jen pořadatel (organizer_user_ids) a admin (ostatní 403); tělo `ProgramInput` (name 1–200, startsAt, endsAt, location 1–200, capacity ≥1, availableForRoles); `endsAt` musí být po `startsAt` (422); 201 s `Program`
3. `GET /api/v1/events/{eventId}/programs/occupancy` — obsazenost bez osobních údajů (US-F7.6); jen pořadatel a admin; `sort=startsAt|-startsAt|fillRate|-fillRate`; odpověď `{ items, totals: { programCount, capacity, signedUpCount } }`; `fillRate = signedUpCount/capacity` (2 desetinná místa)
4. `GET /api/v1/events/{eventId}/programs/{programId}` — detail programu; **veřejný** (security: []); přihlášený volající dostane navíc `isSignedUp`; 404
5. `PATCH /api/v1/events/{eventId}/programs/{programId}` — úprava (US-F7.1); jen pořadatel a admin; `ProgramPatch` (min. 1 pole); `capacity` menší než aktuální počet přihlášených → `409`; špatné časové rozmezí → 422
6. `DELETE /api/v1/events/{eventId}/programs/{programId}` — smazání včetně přihlášek; **jen pořadatel a admin**; 204
7. `POST /api/v1/events/{eventId}/programs/{programId}/signups` — přihlášení volajícího na program (US-F7.3, F7.4); pořadí kontrol přesně dle kontraktu: `404` bez registrace na akci, `409 REGISTRATION_NOT_COMPLETED` (stav ≠ completed), `409 PROGRAM_SELECTION_CLOSED` (mimo okno výběru programů), `409 PROGRAM_NOT_AVAILABLE_FOR_ROLE`, `409 ALREADY_SIGNED_UP`, `409 PROGRAM_TIME_CONFLICT` (kolize s jiným mým programem), `409 PROGRAM_FULL`; odpověď `201 { programId, registrationId, createdAt, freeSpots }`
8. `GET /api/v1/events/{eventId}/programs/{programId}/signups` — jmenný seznam přihlášených (registrationId, code, jméno, signedUpAt) + `total`; jen pořadatel a admin; 401/403/404
9. `DELETE /api/v1/events/{eventId}/programs/{programId}/signups/me` — odhlášení volajícího (US-F7.3); 204; pokud nepřihlášen → 404
10. `GET /api/v1/events/{eventId}/registrations/me/schedule` — můj harmonogram, řazený podle `startsAt` (US-F7.5); odpověď `{ items: [ScheduleItem] }` (programId, name, startsAt, endsAt, location); 401/404

Žádné další endpointy — zejména NE: `/exports*`, `/audit-log`, `/registrations` (seznam), `/groups*` mimo existující.

## Rozsah řezu end-to-end

- **Backend:** model `Program` (UUID PK, `eventId`, `name`, `description` nullable, `startsAt`, `endsAt`, `location`, `capacity ≥1`, `availableForRoles` JSON — prázdné pole = dostupný všem rolím), model `ProgramSignup` (UUID PK, `programId`, `registrationId`, `createdAt`; unikátní dvojice program+registrace). Okno výběru programů: doplň `program_selection_opens_at`/`program_selection_closes_at` (volitelné sloupce, null = výběr stále otevřený) na Event a propoj je přes existující EventCreateSchema/EventUpdateSchema/EventResponseSchema (aditivně, bez změny existujících polí).
- **Kapacita a unikátnost přihlášek se hlídají atomicky** (unikátní index + kontrola počtu v transakci); při náporu nikdy 5xx.
- **Frontend:** veřejný přehled programů akce (řazený dle času), přihlášený vidí tlačítko „Přihlásit/odhlásit“ podle `isSignedUp`, pořadatel vidí obsazenost a smí programy zakládat/upravovat/mazat. Přihlášený uživatel vidí „Můj harmonogram“. Česky, WCAG A/AA.
- **Testy:** rozšiř pytest sadu (in-memory SQLite, asyncio_mode=auto): veřejný seznam řazený podle startsAt, vytvoření programu 201, 403 pro ne-pořadatele, 422 špatné časové rozmezí, detail s isSignedUp, přihlášení na program 201 + freeSpots, ALREADY_SIGNED_UP 409, PROGRAM_FULL 409, PROGRAM_TIME_CONFLICT 409, PROGRAM_SELECTION_CLOSED 409, PROGRAM_NOT_AVAILABLE_FOR_ROLE 409, bez registrace 404, odhlášení 204, můj harmonogram řazený, mazání programu jen pořadatelem 403/204, obsazenost s totals a fillRate.
- **Dokumentace:** aktualizuj `docs/RTM.md` (US-F7.1–F7.6 → soubory), `docs/ARCHITECTURE.md`, `docs/README.md`.

## Pevná pravidla

- **Všechny identifikátory jsou UUID** — nikdy integer.
- Chybové stavy výhradně dle kontraktu (stavové kódy + `ErrorCode`); kapacita je vždy `409 Conflict`.
- Žádná citlivá data v logách. Neměň obsah specifikací. Could (US-X.1, US-X.2) se neimplementují.

## Přijetí řezu (PŘIJETÍ dle plánu)

(1) všech 19 endpointů z M1–M4 funguje beze změny, (2) 10 nových operací programů odpovídá kontraktu včetně pořadí kontrol přihlašování, (3) testy procházejí z kořene projektu s kódem 0, (4) frontend umožní přehled programů, přihlašování a můj harmonogram, (5) dokumentace a RTM aktualizovány.

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Endpointy — KOPIRUJ ZNAK PO ZNAKU. Zachovat (M1–M4, všech 19):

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
POST   /api/v1/events/{eventId}/groups
POST   /api/v1/events/{eventId}/groups/join
GET    /api/v1/events/{eventId}/groups/{groupId}
DELETE /api/v1/events/{eventId}/groups/{groupId}/members/{registrationId}
```

Nové (M5, přesně tyto 10 operací, žádné další):

```
GET    /api/v1/events/{eventId}/programs
POST   /api/v1/events/{eventId}/programs
GET    /api/v1/events/{eventId}/programs/occupancy
GET    /api/v1/events/{eventId}/programs/{programId}
PATCH  /api/v1/events/{eventId}/programs/{programId}
DELETE /api/v1/events/{eventId}/programs/{programId}
POST   /api/v1/events/{eventId}/programs/{programId}/signups
GET    /api/v1/events/{eventId}/programs/{programId}/signups
DELETE /api/v1/events/{eventId}/programs/{programId}/signups/me
GET    /api/v1/events/{eventId}/registrations/me/schedule
```

ZAKÁZANÉ tvary: `/exports*`, `/audit-log`, `/registrations` seznam, `/test-tools/*`, `/compat/*`, `/seed` endpoint.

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
backend/tests/                      (conftest + testy M1 + M2 + M3 + M4 + NOVÉ testy programů)
```

## C. Testy

- **Nikdy PostgreSQL/psycopg2/asyncpg v testech** — výhradně `sqlite+aiosqlite:///:memory:` + dependency override `get_db`.
- `python -m pytest backend/tests/ -q` z kořene projektu, návratový kód 0, žádný test nezavísá.
- `asyncio_mode = auto` v pytest.ini.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-5 slice: CRUD programů (pořadatel/admin) — PŘÍBĚHY: US-F7.1 — ENDPOINTY: POST/GET/PATCH/DELETE /api/v1/events/{eventId}/programs(/...) — PŘIJETÍ: 201/200/204; 403 pro ostatní; 422 časové rozmezí; 409 capacity<signedUpCount — RIZIKA: chybějící 403
P0,MILESTONE-5 slice: veřejný přehled programů dle startsAt — PŘÍBĚHY: US-F7.2 — ENDPOINTY: GET /api/v1/events/{eventId}/programs — PŘIJETÍ: bez přihlášení, řazení, filtry from/to — RIZIKA: špatné řazení
P0,MILESTONE-5 slice: přihlášení/odhlášení na program s pořadím kontrol dle kontraktu — PŘÍBĚHY: US-F7.3, US-F7.4 — ENDPOINTY: POST .../signups, DELETE .../signups/me — PŘIJETÍ: 201 s freeSpots; 409 dle kontraktu; atomická kapacita — RIZIKA: 5xx při náporu
P0,MILESTONE-5 slice: můj harmonogram dle startsAt — PŘÍBĚHY: US-F7.5 — ENDPOINTY: GET /api/v1/events/{eventId}/registrations/me/schedule — PŘIJETÍ: ScheduleItem řazené — RIZIKA: —
P0,MILESTONE-5 slice: obsazenost a jmenné seznamy (pořadatel/admin) — PŘÍBĚHY: US-F7.6 — ENDPOINTY: GET .../programs/occupancy, GET .../signups — PŘIJETÍ: totals + fillRate; jména jen pro pořadatele — RIZIKA: únik osobních údajů
P0,MILESTONE-5 slice: zachování řezů M1–M4 beze změny — PŘÍBĚHY: US-F1.1–F4.4 — ENDPOINTY: všech 19 ze sekce A — PŘIJETÍ: vše funguje — RIZIKA: regrese
P0,MILESTONE-5 slice: frontend programů a harmonogramu — PŘÍBĚHY: US-F7.1–F7.5 — ENDPOINTY: programs operace — PŘIJETÍ: obrazovky v češtině — RIZIKA: —
P0,MILESTONE-5 slice: testy a dokumentace — PŘÍBĚHY: US-F7.1–F7.6 — ENDPOINTY: všechny — PŘIJETÍ: pytest kód 0, RTM aktualizováno — RIZIKA: nekompletní requirements
P1,MILESTONE-6: přehled registrací, exporty a audit — PŘÍBĚHY: US-F8.x — ENDPOINTY: /registrations, /exports*, /audit-log — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-7: kompletní uživatelská dokumentace — PŘÍBĚHY: všechny — ENDPOINTY: — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-8: QA kontrola pokrytí — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-9: release balení — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
```

Tento manifest má přednost před čímkoli výše.
