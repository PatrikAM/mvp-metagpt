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
