# SLICE-8 / MILESTONE-8: QA hluboká kontrola — dokonalá shoda s kontraktem

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (M1–M7 hotové, 34 endpointů, 81 testů). Tento řez je **QA hluboká kontrola**: zjistilo se, že závazný `openAPI.yaml` definuje **36 operací** a implementace jich má 34. Doplň chybějící 2 operace, dodej pole `openRoles` na Event, zarovnej odpovědi s kontraktem a rozšiř testy. Jde o přesnost vůči kontraktu — každá odpověď, chyba i pořadí kontrol dle `openAPI.yaml`.

## Název projektu (PEVNĚ daný)

Název projektu je výhradně **`skaut_registrace_mvp`**.

## INKREMENTÁLNÍ PRAVIDLO (nejdůležitější)

Projekt už obsahuje M1–M7 — všechny stávající endpointy a testy MUSÍ zůstat funkční. Stávajících 34 operací zachovej; přibývají PŘESNĚ tyto 2 nové operace z kontraktu:

1. `GET /api/v1/events/{eventId}/registrations/{registrationId}` — **detail registrace (US-F8.3, F6.1)**; query param `categories` (pole DataCategory; nepovolená kategorie pro roli volajícího → **403**); odpověď = `Registration` + pole `programs: [{ programId, name, startsAt, endsAt }]` (programy, na které je registrován); 401/403/404. Přístup: účastník jen svou (jen vlastní kategorie dle F6.1), vedoucí členy své skupiny, zdravotník/pořadatel/admin dle matice kategorií.
2. `PUT /api/v1/events/{eventId}/registrations/{registrationId}/roles` — **změna rolí pořadatelem (US-F6.2)**; tělo `{ roles: [Role] }` (min 1, unikátní); odpověď = upravená `Registration`; **jen pořadatel a admin** (ostatní 403); 401/403/404/409/422. 409 dle pravidel F5: přiřazení role `group_leader` nezletilému → `LEADER_MUST_BE_ADULT`; odebrání role vedoucímu, který vede skupinu s členy, bez náhrady → konflikt; nezletilý po odebrání `group_leader`/odebrání ze skupiny → `MINOR_REQUIRES_GROUP` (status `awaiting_group`). Záznam do auditu `registration.roles_changed` (details jen názvy polí).

Žádné další nové endpointy — NE: `/release/*`, `/compat/*`, `/docs/*`.

## Další povinné nápravy shody s kontraktem

- **`openRoles` (Event):** model Event dostane pole `openRoles` (JSON, unikátní, BaseRole enum: participant|group_leader, výchozí `[participant, group_leader]`). POST /events i PATCH /events/{eventId} jej přijímají (EventPatch, minItems dle kontraktu) a všechny odpovědi s Event jej vracejí (Event required: `[id, registeredCount, openRoles]`). Kontrola `ROLE_NOT_OPEN` při registraci MUSÍ číst `openRoles` z akce, ne konstantu.
- **`POST /api/v1/test/login-as`** dle kontraktu: tělo `{ email }` → token/cookie pro testový účet (jen APP_ENV=test; 404 mimo test env nebo neznámý e-mail). Stávající variantu `POST /api/v1/test/login-as/{user_id}` ZACHOVEJ (nezávisle na sobě).
- **`GET /api/v1/events/{eventId}/groups` dle kontraktu:** odpověď `PageMeta` + `{ items: [Group] }`, parametry `page`, `pageSize`; přístup: **pořadatel a admin vidí všechny skupiny, ostatní jen svou** (ne člena všechny!). `Group` = `{ id, eventId, name, joinCode?, leaderRegistrationId, leaderName, memberCount }`; `joinCode` vidí jen vedoucí dané skupiny, pořadatel a admin (ostatním chybí/null).
- **Zamčené kontroly:** pořadí kontrol registrace a přihlášky na program zůstává přesně dle kontraktu; všechna ID jsou UUID; chybové kódy dle `ErrorCode`.

## Rozsah řezu end-to-end

- Backend: 2 nové operace + openRoles + login-as body varianta + groups list dle kontraktu; audit `registration.roles_changed`.
- Frontend: `AdminPanel.ts` — detail registrace (volba kategorií), změna rolí z přehledu; `api.ts` doplň služby (`getRegistrationDetail`, `updateRoles`). Češtině, WCAG A/AA.
- Testy: rozšiř sadu — detail registrace (200 s programs, 403 nepovolená kategorie, 404), PUT roles (pořadatel OK + audit roles_changed, 403 pro ostatní, 409 LEADER_MUST_BE_ADULT, 422 prázdné/duplicitní role), openRoles (výchozí hodnota v odpovědích, PATCH openRoles, ROLE_NOT_OPEN respektuje openRoles), login-as body varianta, groups list PageMeta + přístup „ostatní jen svou" + joinCode skrytí. Stávající testy přizpůsob nové obálce groups list (změna zdokumentuj v RTM).
- Dokumentace: `docs/RTM.md` — US-F6.2 a US-F8.3 přejdou na Hotovo s novými endpointy; `docs/README.md` — tabulka rozšířena na 36 operací; `docs/USER-GUIDE.md` — kapitoly o detailu registrace a změně rolí.

## Pevná pravidla

- **Všechny identifikátory jsou UUID** — nikdy integer.
- Testy výhradně `sqlite+aiosqlite:///:memory:` + override `get_db`; `python -m pytest backend/tests -q` z kořene, kód 0.
- Neměň obsah specifikací. Could (US-X.1, US-X.2) se neimplementuje.

## Přijetí řezu (PŘIJETÍ dle plánu)

(1) všech 36 operací kontraktu odpovídá openAPI.yaml, (2) GET detail registrace vrací Registration + programs, 403 na nepovolenou kategorii, (3) PUT roles jen pořadatel/admin + audit roles_changed + F5 pravidla, (4) openRoles v modelu, POST/PATCH/odpovědích i kontrole ROLE_NOT_OPEN, (5) groups list = PageMeta + items s přístupem dle kontraktu a skrytým joinCode, (6) login-as body varianta, (7) testy kód 0, (8) RTM/README/USER-GUIDE aktualizovány.

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Endpointy — KOPIRUJ ZNAK PO ZNAKU. Stávajících 34 zachovat + PŘESNĚ 2 nové (celkem 36):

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
GET  /api/v1/events/{eventId}/groups
GET  /api/v1/events/{eventId}/exports/columns
POST /api/v1/events/{eventId}/exports
GET  /api/v1/events/{eventId}/audit-log
```

Pozor: `GET /api/v1/events/{eventId}/registrations/{registrationId}` a `PUT .../roles` jsou NOVÉ. `POST /api/v1/test/login-as` (tělo `{email}`) vedle existujícího `/{user_id}`. ZAKÁZANÉ tvary: `/release/*`, `/compat/*`, `/docs/*`, `/seed`.

## B. Povinné soubory (zachovat existující + doplnit chybějící):

```
docker-compose.yml
Dockerfile.backend
Dockerfile.frontend
requirements.txt                    (v kořenu projektu, KOMPLETNÍ)
pytest.ini                          (asyncio_mode = auto)
frontend/package.json
frontend/index.html
frontend/vite.config.ts
backend/app/seed.py nebo ekvivalent
docs/README.md, docs/ARCHITECTURE.md, docs/ADR.md, docs/RTM.md, docs/USER-GUIDE.md
backend/tests/                      (conftest + testy M1–M7 + NOVÉ testy M8)
```

## C. Testy

- **Nikdy PostgreSQL/psycopg2/asyncpg v testech** — výhradně `sqlite+aiosqlite:///:memory:` + dependency override `get_db`.
- `python -m pytest backend/tests/ -q` z kořene projektu, návratový kód 0, žádný test nezavísá.
- `asyncio_mode = auto` v pytest.ini.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-8 slice: detail registrace — PŘÍBĚHY: US-F8.3, US-F6.1 — ENDPOINTY: GET /api/v1/events/{eventId}/registrations/{registrationId} — PŘIJETÍ: 200 Registration+programs; 403 nepovolená kategorie; 404 — RIZIKA: únik kategorií
P0,MILESTONE-8 slice: změna rolí pořadatelem — PŘÍBĚHY: US-F6.2 — ENDPOINTY: PUT .../registrations/{registrationId}/roles — PŘIJETÍ: jen pořadatel/admin; audit roles_changed; 409 dle F5 — RIZIKA: obejít F5 pravidla
P0,MILESTONE-8 slice: openRoles na Event — PŘÍBĚHY: US-F2.1 — ENDPOINTY: POST /events, PATCH /events/{eventId}, POST .../registrations — PŘIJETÍ: výchozí [participant, group_leader]; ROLE_NOT_OPEN čte z akce — RIZIKA: —
P0,MILESTONE-8 slice: groups list dle kontraktu — PŘÍBĚHY: US-F8.2 — ENDPOINTY: GET /api/v1/events/{eventId}/groups — PŘIJETÍ: PageMeta+items, page/pageSize; ostatní vidí jen svou; joinCode jen vedoucí/pořadatel/admin — RIZIKA: regrese M6
P0,MILESTONE-8 slice: login-as dle kontraktu — PŘÍBĚHY: US-F1.1 — ENDPOINTY: POST /api/v1/test/login-as — PŘIJETÍ: tělo {email}; 404 mimo test env; stará varianta zachována — RIZIKA: —
P0,MILESTONE-8 slice: zachování M1–M7 — PŘÍBĚHY: US-F1.1–F9.2 — ENDPOINTY: stávajících 34 — PŘIJETÍ: vše funguje, testy kód 0 — RIZIKA: regrese
P0,MILESTONE-8 slice: frontend detail + role — PŘÍBĚHY: US-F8.3, US-F6.2 — ENDPOINTY: nové operace — PŘIJETÍ: obrazovky v češtině — RIZIKA: —
P0,MILESTONE-8 slice: testy a dokumentace — PŘÍBĚHY: US-F6.2, US-F8.3 — ENDPOINTY: všechny — PŘIJETÍ: pytest kód 0, RTM/README/USER-GUIDE aktualizovány — RIZIKA: —
P1,MILESTONE-9: release balení — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
```

Tento manifest má přednost před čímkoli výše.
