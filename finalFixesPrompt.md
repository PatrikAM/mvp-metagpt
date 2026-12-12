# SLICE-10 / FINAL FIXES: propojení frontend modulů (App zamrzlá na slice-1/2)

Pokračuj ve stávajícím projektu **`skaut_registrace_mvp`** (M1–M9 hotové, backend 100 % kompletní: 37 cest, 95 testů). Backend se NEDOTKNI. Tento řez čistí **frontend**: hlavní `App.tsx` je stále ve stavu milníku M1 — po přihlášení zobrazuje jen statický placeholder („Zde budete moci registrovat na skautské akce … v dalším milníku (MILESTONE-2)") a **žádný z komponent vytvořených v řezech M2–M8 není připojen**. Uživatel se může jen přihlásit/odhlásit.

## Název projektu (PEVNĚ daný)

Název projektu je výhradně **`skaut_registrace_mvp`**.

## Diagnóza (co zjistila analýza — oprav PŘESNĚ toto)

1. **`App.tsx` není propojen s žádným modulem:** neimportuje ani nevykresluje `EventList`, `EventDetail`, `EventForm`, `RegistrationPanel`, `ProgramPanel`, `GroupPanel`, `AdminPanel`. Chybí jakákoli navigace mezi obrazovkami.
2. **Nekompatibilní model komponent:** `AdminPanel.tsx` a `ProgramPanel.tsx` jsou správné React funkční komponenty (FC + props + hooks). Ostatních **5 souborů (`EventList.tsx`, `EventDetail.tsx`, `EventForm.tsx`, `RegistrationPanel.tsx`, `GroupPanel.tsx`) NENÍ React komponenta** — exportuje třídu s metodou `render(...): string`, která vrací HTML řetězec a mantinel obstarává přes `container.innerHTML` + přímé DOM listenery. Takto je v Reactu nelze použít (React by je nikdy nenamontoval; listener přes innerHTML se ztratí). **Je nutné je přepsat na React FC komponenty** (JSX + hooks), se zachováním vizuálu (Tailwind třídy), češtiny a chování (WCAG A/AA, `escapeHtml` už není potřeba — JSX escapuje sám).
3. **Chybí role-based viditelnost:** admin/pořadatel potřebuje vidět správu akcí (EventForm) a přehled účastníků (AdminPanel); zdravotník AdminPanel s kategoriemi health/diet; účastník/vedoucí RegistrationPanel, ProgramPanel, GroupPanel.
4. **Služby v `services/api.ts` jsou KOMPLETNÍ** (apiService + programService + adminService + agregát `fullApiService` jako default export) — NEMĚŇ je, jen je konzistentně používej (importy pojmenované: `apiService`, `programService`, `adminService`).

## Požadovaný výsledek (propojení všech modulů)

V `App.tsx` (bez router knihovny — stačí stav `view` + `selectedEventId`):

- **Nepřihlášen:** stávající mock skautIS login (zachovej 1:1).
- **Přihlášen — přehled akcí:** `EventList` (stránkování, klik na akci → detail). Admin/organizátor navíc tlačítko „Nová akce" → `EventForm` (vytvoření; úprava z detailu).
- **Detail akce (`EventDetail`):** záložky dle role:
  - **Moje přihláška** (`RegistrationPanel`) — všichni přihlášení; registrace na akci, editace vlastních polí.
  - **Programy** (`ProgramPanel`) — všichni; přihlašování na programy, obsazenost, rozvrh; pořadatel navíc CRUD programů.
  - **Skupiny** (`GroupPanel`) — všichni; založení/připojení skupiny, vedoucí spravuje členy.
  - **Správa** (`AdminPanel`) — JEN pořadatel/admin (přehled registrací s kategoriemi dle role, export CSV, audit log, změna rolí); zdravotník vidí kategorie health/diet.
- Po akcích (registrace, přihláška programu, změna) zobrazuj Czech success/error zprávy (existující `successMessage`/`error` stav využij).
- Zachovej header (přihlášený uživatel, odhlášení) i test utilities sekci.

## Pevná pravidla

- **Backend: žádná změna.** Žádný nový endpoint, žádná změna schémat — všech 37 cest a 95 backend testů zůstává 1:1.
- **`services/api.ts`: žádná změna** služeb a typů (přípustné jen doplnění chybějícího typu, pokud při přepisu komponent reálně chybí — nic nemaž).
- Všechny texty v **češtině**, WCAG A/AA (labely, aria, focus ringy).
- `npm run build` (tsc + vite) z `frontend/` musí projít s kódem 0 — žádné `any` obcházení typů, žádné `dangerouslySetInnerHTML`.
- Neměň obsah specifikací (`specs/`).

## Přijetí řezu (PŘIJETÍ)

(1) Po přihlášení uživatel vidí seznam akcí a projde celý tok: detail akce → registrace → programy → skupiny → admin správa, (2) všech 7 komponent je skutečně importováno a vykresleno v App (žádná není mrtvá), (3) žádný soubor komponent už neexportuje třídu s `render(): string` — všechny jsou React FC, (4) viditelnost záložek dle role, (5) `npm run build` exit 0, (6) backend netknut (37 cest, pytest 95/95), (7) App.tsx už neobsahuje placeholder text o MILESTONE-2.

---

# ZÁVAZNÝ DODACÍ MANIFEST (porušení čehokoli = zamítnutí)

## A. Backend endpointy — NEMĚNIT. Všech 37 cest zůstává přesně takto:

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
GET  /api/v1/events/{eventId}/exports/columns
POST /api/v1/events/{eventId}/exports
GET  /api/v1/events/{eventId}/audit-log
```

## B. Povinné soubory (zachovat + přepsat uvedené):

```
frontend/src/App.tsx                (PŘEPSAT: navigace + napojení všech modulů)
frontend/src/components/EventList.tsx          (PŘEPSAT na React FC)
frontend/src/components/EventDetail.tsx        (PŘEPSAT na React FC)
frontend/src/components/EventForm.tsx          (PŘEPSAT na React FC)
frontend/src/components/RegistrationPanel.tsx  (PŘEPSAT na React FC)
frontend/src/components/GroupPanel.tsx         (PŘEPSAT na React FC)
frontend/src/components/ProgramPanel.tsx       (zachovat FC, dolaď dle potřeby)
frontend/src/components/AdminPanel.tsx         (zachovat FC, dolaď dle potřeby)
frontend/src/services/api.ts        (zachovat — jen výjimečně doplnit chybějící typ)
frontend/package.json, tsconfig.json, vite.config.ts, index.html, postcss.config.js, tailwind.config.js, src/index.css (neměnit, pokud není nutné)
backend/                            (NEDOTKNOUT SE VŮBEC)
docs/RTM.md                         (přidej poznámku M10/final-fixes: frontend propojen)
```

## C. Testy a build

- Backend testy se nemění: `python -m pytest backend/tests -q` z kořene projektu, kód 0, 95 testů.
- `npm run build` v `frontend/` — tsc + vite, exit 0.
- Frontend smoke: `curl http://localhost:3000/` vrací HTML s `<div id="root">`.

## D. Schválený plán (Requirement Pool — přepiš 1:1 do PRD)

```
P0,MILESTONE-10 slice: App navigace — PŘÍBĚHY: US-F2.1, US-F8.1 — ENDPOINTY: GET /events, GET /events/{eventId} — PŘIJETÍ: přehled akcí → detail, žádný placeholder text — RIZIKA: regrese přihlášení
P0,MILESTONE-10 slice: přepis 5 vanilla komponent na React FC — PŘÍBĚHY: US-F2.2, US-F2.3, US-F3.1, US-F4.1, US-F5.1 — ENDPOINTY: beze změny — PŘIJETÍ: žádná třída s render(): string, build exit 0 — RIZIKA: ztráta chování při přepisu
P0,MILESTONE-10 slice: záložky v detailu dle role — PŘÍBĚHY: US-F3.2, US-F4.2, US-F6.1, US-F6.2, US-F8.2 — ENDPOINTY: programs, groups, registrations, roles, exports, audit-log — PŘIJETÍ: AdminPanel jen pořadatel/admin, medic vidí health/diet — RIZIKA: viditelnost kategorií
P0,MILESTONE-10 slice: formulář akce pro admina — PŘÍBĚHY: US-F8.1 — ENDPOINTY: POST /events, PATCH /events/{eventId} — PŘIJETÍ: vytvoření i úprava z UI — RIZIKA: validace
P0,MILESTONE-10 slice: zachování M1–M9 — PŘÍBĚHY: všechny — ENDPOINTY: všech 37 cest — PŘIJETÍ: pytest 95/95, backend netknut — RIZIKA: regrese
```

Tento manifest má přednost před čímkoli výše.
