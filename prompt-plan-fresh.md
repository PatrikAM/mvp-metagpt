Tvým úkolem je připravit **pouze plán** (žádnou implementaci) MVP registračního systému akcí pro organizaci Junák – český skaut, z. s.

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

Plán bude po schválení realizován **po jednotlivých řezech, každý zvláštním během týmu, s pauzou a schválením mezi řezy**. Proto je rozpad do řezů nejdůležitější částí plánu a musí být **přesný a uzavřený**.

### 3.1 Rozpad na vertikální řezy `SLICE-1`..`SLICE-N` (definuje ProjectManager na začátku plánu)

Pro každý řez přesně tato tabulková řádku:

- **Název řezu**
- **Pokryté příběhy**: přesná ID `US-Fx.y` (součet přes všechny řezy = 100 % z 22 Must + 7 Should; žádná duplicita; Could se neimplementuje)
- **Endpointy z `openAPI.yaml`**: přesné cesty a metody, doslova z kontraktu (součet přes řezy = 100 % endpointů kontraktu, včetně `/health`, `/test/reset`, `/test/login-as`, `/test/bulk-users`); endpointy v řezech se nededuplikují — každý endpoint je právě v jednom řezu
- **Závislosti na předchozích řezech** (co musí již existovat)
- **Hlavní rizika a jejich mírnění** (1–2 věty)

Pravidla pro řezy: každý řez je end-to-end celek (backend + DB + frontend v češtině + pytest testy + spustitelný výsledek); žádný řez není horizontální vrstva („celý backend“, „celé UI“, „všechny testy“); první řez obsahuje infrastrukturu, `/health`, testovací endpointy a autentizaci; pořadí řídí závislosti mezi příběhy.

### 3.2 Architektura

Přehled komponent backendu a frontendu, struktura adresářů, datový model (entity, vztahy, klíčová omezení včetně atomické kontroly kapacity programů a akcí a pravidla nezletilých). Všechny entity definované (včetně `Event` a `AuditLog`). Všechny identifikátory UUID (`format: uuid`).

### 3.3 Bezpečnostní rozhodnutí

Autentizace (simulace skautISu), **vyjmenovaná RBAC matice**: role (účastník, vedoucí skupiny, pořadatel, administrátor, programový tým) × kategorie údajů (`basic`/`contact`/`health`) × právo čtení/zápisu, server-side; zamykání kapacit (`SELECT … FOR UPDATE`).

### 3.4 Strategie testů

Unit + integrační pytest, cílové pokrytí ≥ 70 % řádků / 60 % větví; konkrétní plán ověření souběhu US-F7.4 (paralelní přihlášení na poslední volné místo, obsazenost nikdy nepřekročí kapacitu, přebytečné požadavky dostanou `409`).

### 3.5 Dokumentace

Osnova `docs/ARCHITECTURE.md`, `docs/ADR.md`, `docs/RTM.md`, `docs/README.md` a plán, který řez kterou část doplňuje (RTM: mapování `US-Fx.y` → backend, frontend, testy).

### 3.6 Otevřené otázky

Cokoli nejednoznačného ve specifikacích zapiš sem; nerozhoduj o sousledu sám.

## 4. Pevná pravidla

- Nejsi v této fázi vývojář: **nepiš žádný produkční kód, žádné testy, žádné soubory implementace**. Výstupem je plán jako strukturovaný text.
- Nikdy si nevymýšlej API: „Full API spec“ (i kdekoliv jinde) smí obsahovat jen doslovné cesty, metody a kódy z `openAPI.yaml`; překročení kapacity je vždy `409 Conflict`.
- Plán musí být v češtině (identifikátory `US-Fx.y`, cesty a kódy chyb v původním znění ze specifikací).
