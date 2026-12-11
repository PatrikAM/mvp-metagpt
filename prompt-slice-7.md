# SLICE-7 / MILESTONE-7: Kompletní uživatelská a vývojářská dokumentace

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (obsahuje MILESTONE-1: auth/health/test, MILESTONE-2: CRUD akcí, MILESTONE-3: registrace a kódy, MILESTONE-4: skupiny, MILESTONE-5: programy a harmonogram, MILESTONE-6: přehled registrací, exporty a audit). Tento řez je **čistě dokumentační**: doplň kompletní uživatelskou dokumentaci a dokonči vývojářskou dokumentaci tak, aby přesně odrážela veškerou funkcionalitu M1–M6. **Neimplementuj žádný nový kód, endpoint ani funkci** — žádné změny chování, jen dokumenty. Specifikace `user-stories.md` a `openAPI.yaml` jsou připojeny na konci tohoto zadání.

## Název projektu (PEVNĚ daný)

Název projektu je výhradně **`skaut_registrace_mvp`**.

## INKREMENTÁLNÍ PRAVIDLO (nejdůležitější)

Projekt už obsahuje řezy MILESTONE-1 až MILESTONE-6 — ty MUSÍ zůstat funkční beze změny:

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
GET  /api/v1/events/{eventId}/registrations
GET  /api/v1/events/{eventId}/groups
GET  /api/v1/events/{eventId}/exports/columns
POST /api/v1/events/{eventId}/exports
GET  /api/v1/events/{eventId}/audit-log
```

Všechny soubory, endpointy, modely, testy a dokumenty zachovej (rozšiřuj, nikdy nemaž ani nepřejmenovávej). ZAKÁZÁNO vytvářet „compatibility" či „status" endpointy místo dokumentace.

## Rozsah řezu end-to-end (PŘÍBĚHY: všechny — dokumentace)

- **`docs/USER-GUIDE.md` (NOVÝ, hlavní dodávka):** kompletní uživatelská příručka v češtině pro všechny role (účastník, vedoucí skupiny, zdravotník, pořadatel, admin). Musí pokrýt celý životní cyklus: přihlášení přes skautIS simulaci (mock osoby a přihlašovací kódy), založení a správa akce (kapacity, uzamčení termínů), registrace na akci (identifikační kódy, role účastník/vedoucí/zdravotník, kategorie dat basic/contact/health/diet, přihlášení k replaced zdravotníkovi), skupiny (založení, připojení kódem, kapacity, odebrání člena), programy a harmonogram (kapacity, obsazenost, přihlašování/odhlašování), přehled registrací s filtry a stránkováním, export CSV (výběr sloupců, kdo vidí zdravotní data), audit log (kdo/kdy/co, bez citlivých hodnot). Každá kapitola: krok za krokem, s uvedením odpovídajícího endpointu z kontraktu a chybových stavů (401/403/404/409/422) s vysvětlením, co znamenají pro uživatele.
- **`docs/README.md`:** finální verze — spuštění lokálně (backend, frontend) i přes Docker Compose, spuštění testů, struktura repa, přehled všech 34 endpointů, přehled dokumentačních souborů.
- **`docs/ARCHITECTURE.md`:** finální verze — vrstvy (routery → služby → modely), RBAC matice rolí × endpointů, strategie UUID, zamykání kapacit, audit log návrh, frontend komponenty (`EventList`, `EventForm`, `EventDetail`, `RegistrationPanel`, `GroupPanel`, `ProgramPanel`, `AdminPanel`), konfigurace.
- **`docs/ADR.md`:** alespoň tyto ADR: skautIS simulace, RBAC matice, zamykání kapacit, struktura repa, UUID strategie, audit log bez hodnot polí, CSV export s BOM.
- **`docs/RTM.md`:** kompletní mapování všech příběhů `US-F1.1` až `US-F9.2` (22 Must + 7 Should) → backend soubory, frontend soubory, testy. Řádky M1–M6 zachovej, doplň chybějící (dokumentace → `docs/USER-GUIDE.md`, `docs/README.md`, `docs/ARCHITECTURE.md`, `docs/ADR.md`).
- **Konzistence:** dokumenty NESMÍ popisovat endpointy ani chování, které v kódu není, a NESMÍ opomenout žádný z 34 endpointů. Čeština, WCAG A/AA nechte v popisu frontendu beze změn.

Žádné nové endpointy — zejména NE: `/docs/*` endpointy, `/release/*`, `/compat/*`, `/help/*`.

## Pevná pravidla

- **Všechny identifikátory jsou UUID** — nikdy integer (v dokumentaci i příkladech).
- Dokumentace popisuje realný stav kódu M1–M6; nepřibývá žádná funkce.
- Neměň obsah specifikací. Could (US-X.1, US-X.2) se neimplementuje a v RTM se neuvádí jako implementované.

## Přijetí řezu (PŘIJETÍ dle plánu)

(1) všech 34 endpointů z M1–M6 funguje beze změny, (2) `docs/USER-GUIDE.md` existuje a pokrývá všechny role a všechny funkce M1–M6, (3) `docs/README.md`, `docs/ARCHITECTURE.md`, `docs/ADR.md` jsou finální a konzistentní s kódem, (4) `docs/RTM.md` mapuje 100 % příběhů US-F1.1–F9.2, (5) testy procházejí z kořene projektu s kódem 0 (žádná změna chování).

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Endpointy — KOPIRUJ ZNAK PO ZNAKU. Zachovat (M1–M6, všech 34) — ŽÁDNÉ NOVÉ:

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
GET  /api/v1/events/{eventId}/registrations
GET  /api/v1/events/{eventId}/groups
GET  /api/v1/events/{eventId}/exports/columns
POST /api/v1/events/{eventId}/exports
GET  /api/v1/events/{eventId}/audit-log
```

ZAKÁZANÉ tvary: jakýkoli endpoint navíc, `/docs/*`, `/help/*`, `/release/*`, `/compat/*`, `/seed` endpoint, `/status`.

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
docs/README.md, docs/ARCHITECTURE.md, docs/ADR.md, docs/RTM.md
docs/USER-GUIDE.md                  (NOVÉ — hlavní dodávka tohoto řezu)
backend/tests/                      (conftest + testy M1 + M2 + M3 + M4 + M5 + M6 — BEZE ZMĚNY)
```

## C. Testy

- **Nikdy PostgreSQL/psycopg2/asyncpg v testech** — výhradně `sqlite+aiosqlite:///:memory:` + dependency override `get_db`.
- `python -m pytest backend/tests/ -q` z kořene projektu, návratový kód 0, žádný test nezavísá.
- `asyncio_mode = auto` v pytest.ini.
- Řez M7 NESMÍ měnit ani přidávat testy — sada M1–M6 zůstává beze změny a musí procházet.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-7 slice: kompletní uživatelská příručka — PŘÍBĚHY: všechny — ENDPOINTY: — — PŘIJETÍ: docs/USER-GUIDE.md pokrývá všechny role (účastník, vedoucí, zdravotník, pořadatel, admin) a celý životní cyklus M1–M6, krok za krokem, v češtině — RIZIKA: neúplné pokrytí rolí
P0,MILESTONE-7 slice: finální README — PŘÍBĚHY: — — ENDPOINTY: — — PŘIJETÍ: docs/README.md: spuštění lokálně i Docker, testy, struktura repa, přehled 34 endpointů — RIZIKA: —
P0,MILESTONE-7 slice: finální architektura a ADR — PŘÍBĚHY: — — ENDPOINTY: — — PŘIJETÍ: docs/ARCHITECTURE.md + docs/ADR.md (skautIS simulace, RBAC, zamykání kapacit, struktura repa, UUID, audit bez hodnot, CSV BOM) — RIZIKA: —
P0,MILESTONE-7 slice: kompletní RTM — PŘÍBĚHY: US-F1.1–F9.2 — ENDPOINTY: — — PŘIJETÍ: 100 % příběhů mapováno na backend/frontend/testy — RIZIKA: nefalešné mapování
P0,MILESTONE-7 slice: zachování řezů M1–M6 beze změny — PŘÍBĚHY: US-F1.1–F9.2 — ENDPOINTY: všech 34 ze sekce A — PŘIJETÍ: vše funguje, testy kód 0 — RIZIKA: regrese
P1,MILESTONE-8: QA kontrola pokrytí — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
P1,MILESTONE-9: release balení — PŘÍBĚHY: — — PŘIJETÍ: — RIZIKA: —
```

Tento manifest má přednost před čímkoli výše.
