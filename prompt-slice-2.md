# SLICE-2 / MILESTONE-2: CRUD akcí (events) s časovým oknem a kapacitou

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (adresář `workspace/skaut_registrace_mvp`, Projekt začal řezem MILESTONE-1). Implementuj **pouze tento vertikální řez**: CRUD akcí dle schváleného plánu (MILESTONE-2) — příběhy `US-F2.1`–`US-F2.5` (datové základy registrace na akci: časové okno registrace a kapacita žijí na entitě Event; samotné přihlášky jsou předmětem MILESTONE-3, NEIMPLEMENTUJ je). Specifikace `user-stories.md` a `openAPI.yaml` (závazný API kontrakt) jsou připojeny na konci tohoto zadání.

## Název projektu (PEVNĚ daný)

Název projektu (pole „Project Name“ v PRD i adresář) je výhradně **`skaut_registrace_mvp`**.

## INKREMENTÁLNÍ PRAVIDLO (nejdůležitější)

Projekt už obsahuje řez MILESTONE-1 a ten MUSÍ zůstat funkční beze změny chování:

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

Všechny soubory, endpointy, modely, testy a dokumenty z MILESTONE-1 zachovej (můžeš je rozšiřovat, nikdy nesmaž ani nepřejmenuj). Doplň NOVÉ: CRUD akcí.

## Kontrolní seznam NOVÝCH endpointů (přesně těchto 4 operací, doslovné cesty z `openAPI.yaml`, globální prefix `/api/v1`)

1. `GET /api/v1/events` — veřejný stránkovaný seznam akcí (Page + PageSize, PageMeta + items: Event)
2. `POST /api/v1/events` — založení akce, jen admin (US-F8.1 role), 201 / 401 / 403 / 422
3. `GET /api/v1/events/{eventId}` — veřejný detail akce, 200 / 404
4. `PATCH /api/v1/events/{eventId}` — úprava akce (časové okno US-F2.3, kapacita US-F2.5); `organizerUserIds` smí měnit jen admin; 200 / 401 / 403 / 404 / 422

Žádné další endpointy — zejména NE: `/events/{eventId}/registrations*`, `/groups*`, `/programs*`, `/exports*`, `/audit-log*` (ty patří do pozdějších řezů).

## Rozsah řezu end-to-end

- **Backend:** model `Event` (UUID PK, název, popis, termín konání, `registrationOpenAt`/`registrationCloseAt` (US-F2.3), `capacity` (US-F2.5), `organizerUserIds`, auditní pole), schémata `Event`, `EventInput`, `EventPatch`, `PageMeta` přesně dle `openAPI.yaml`; validace časového okna (open < close); stránkování dle kontraktu; oprávnění na serveru (403 pro ne-admina při POST/PATCH, `organizerUserIds` jen admin); `test/reset` rozšiř o smazání akcí + seed výchozí akce s fixním UUID `11111111-1111-4111-8111-111111111111`.
- **Frontend:** stránka se seznamem akcí (veřejná, stránkovaná), detail akce, admin formulář pro založení/úpravu akce včetně časového okna a kapacity, česky, WCAG A/AA.
- **Testy:** rozšiř pytest sadu (in-memory SQLite, asyncio_mode=auto) o nové endpointy: seznam + stránkování, detail, 404, vytvoření adminem 201, vytvoření ne-adminem 403, PATCH kapacity/okna, PATCH organizerUserIds ne-adminem 403, validace okna 422.
- **Dokumentace:** aktualizuj `docs/RTM.md` (US-F2.1–F2.5 → soubory), `docs/ARCHITECTURE.md`, `docs/README.md`; ADR doplň jen pokud měníš rozhodnutí.

## Pevná pravidla

- **Všechny identifikátory jsou UUID** — nikdy integer.
- Chybové stavy výhradně dle kontraktu (stavové kódy + `ErrorCode` z `openAPI.yaml`).
- Žádná citlivá data v logách. Neměň obsah specifikací. Could (US-X.1, US-X.2) se neimplementují.

## Přijetí řezu (PŘIJETÍ dle plánu)

(1) všech 8 endpointů z MILESTONE-1 funguje beze změny, (2) 4 nové operace events odpovídají kontraktu, (3) testy procházejí z kořene projektu s kódem 0, (4) frontend zobrazuje seznam/detail akcí a admin editaci, (5) dokumentace a RTM aktualizovány.

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Endpointy — KOPIRUJ ZNAK PO ZNAKU. Zachovat (MILESTONE-1):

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

Nové (MILESTONE-2, přesně tyto 4 operace, žádné další):

```
GET   /api/v1/events
POST  /api/v1/events
GET   /api/v1/events/{eventId}
PATCH /api/v1/events/{eventId}
```

ZAKÁZANÉ tvary (zamítnuty v předchozích řízeních): `/test-tools/*`, `/seed` endpoint, jakékoli `/registrations*`, `/groups*`, `/programs*`.

## B. Povinné soubory (zachovat existující + doplnit chybějící):

```
docker-compose.yml
Dockerfile.backend
Dockerfile.frontend
requirements.txt                    (v kořenu projektu, KOMPLETNÍ: fastapi, uvicorn, sqlalchemy[asyncio], aiosqlite, greenlet, pydantic, pydantic-settings, httpx, pytest, pytest-asyncio)
frontend/package.json
frontend/index.html
frontend/vite.config.ts
backend/app/seed.py nebo ekvivalent (seed: mock osoby + výchozí akce UUID 11111111-1111-4111-8111-111111111111)
docs/README.md, docs/ARCHITECTURE.md, docs/ADR.md, docs/RTM.md
backend/tests/                      (conftest + testy M1 + NOVÉ testy events)
```

## C. Testy

- **Nikdy PostgreSQL/psycopg2 v testech** — výhradně `sqlite+aiosqlite:///:memory:` + dependency override `get_db`.
- `python -m pytest backend/tests/ -q` z kořene projektu, návratový kód 0, žádný test nezavísá.
- `asyncio_mode = auto` v pytest konfiguraci.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-2 slice: CRUD akcí (4 operace ze sekce A) — PŘÍBĚHY: US-F2.3, US-F2.5, US-F8.1 — ENDPOINTY: GET/POST /api/v1/events, GET/PATCH /api/v1/events/{eventId} — PŘIJETÍ: testy kód 0, endpointy dle kontraktu — RIZIKA: záměna cest, smazání řezu M1
P0,MILESTONE-2 slice: zachování řezu M1 beze změny — PŘÍBĚHY: US-F1.1, US-F1.2 — ENDPOINTY: všech 8 ze sekce A — PŘIJETÍ: M1 endpointy fungují — RIZIKA: regrese
P0,MILESTONE-2 slice: seed výchozí akce 11111111-1111-4111-8111-111111111111 + rozšíření test/reset — PŘÍBĚHY: US-F2.1 — ENDPOINTY: POST /api/v1/test/reset — PŘIJETÍ: reset vrátí systém do výchozího stavu včetně akce — RIZIKA: chybějící seed
P0,MILESTONE-2 slice: frontend seznam/detail/editace akcí — PŘÍBĚHY: US-F2.3, US-F2.5 — ENDPOINTY: GET /api/v1/events, GET/PATCH /api/v1/events/{eventId}, POST /api/v1/events — PŘIJETÍ: obrazovky v češtině, WCAG A/AA — RIZIKA: chybějící package.json
P0,MILESTONE-2 slice: testy a dokumentace — PŘÍBĚHY: US-F2.1–F2.5 — ENDPOINTY: všechny — PŘIJETÍ: pytest kód 0, RTM aktualizováno — RIZIKA: nekompletní requirements.txt
P1,MILESTONE-7: kompletní uživatelská dokumentace — PŘÍBĚHY: všechny — ENDPOINTY: — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-8: QA kontrola pokrytí — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-9: release balení — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
```

Tento manifest má přednost před čímkoli výše.
