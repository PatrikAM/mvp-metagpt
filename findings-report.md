# Zpráva o nálezech — varianta A (MetaGPT), projekt skaut_registrace_mvp

Datum: 2026-12-12 · Varianta: A (MetaGPT + Gemini) · Stav projektu: M1–M10 hotové, 37 API cest, 95 backend testů

Tato zpráva shrnuje nálezy ze zkušebního běhu skrytých akceptačních testů a z celého
průběhu vývoje (procesní nálezy, limity, náklady). Doporučený postup měření byl
dodržen: finální kód, čistá databáze (`docker compose down -v` + `up --build`),
`npm ci`, `npm test`.

---

## 1. Akceptační testy — výsledek zkušebního běhu

**Výsledek: BLOKOVÁNO v globálním setupu** (sada nespustila žádný test).

Postup: `npm ci` ✅ → instalace Chromium ✅ → health check `GET /api/v1/health` ✅ (po
restartu stacku na čisté DB) → **detekce administrátora ❌** →

```
BLOKOVÁNO: v simulaci skautISu není osoba s isAdmin=true.
Lze nastavit ADMIN_EMAIL nebo ADMIN_PERSON_ID (a zapsat jako odchylku do hodnocení).
```

### 1.1 Ověřené odchylky API od toho, co sada očekává

Nálezy byly ověřeny přímými voláními proti běžícímu API (ne jen odhadem):

| # | Co sada očekává | Co varianta A dělá | Dopad |
|---|---|---|---|
| 1 | `GET /auth/skautis-mock/persons` → `{items: [{personId, …}]}` | holé pole `[{username, display_name, role, id, created_at}]` | setup neiteruje žádné osoby |
| 2 | `POST /auth/skautis-mock/login` s tělem `{personId}` | **422** — varianta přijímá `{user_id}` | přihlášení osobou selže |
| 3 | přihlašovací odpověď `{token, user: {…, isAdmin: true}}` | holý `UserResponse`, bez tokenu, bez `isAdmin` (jen `role: "admin"`) | admin nenalezen ani cestou `ADMIN_EMAIL` (kontroluje `r.json.user.isAdmin`) |
| 4 | autentizace `Authorization: Bearer <token>` | HTTP-only session cookie | i po obejítí setupu by většina volání dostala 401 |
| 5 | `POST /test/login-as` `{email}` (jen APP_ENV=test) | existuje (M8), ale vrací holý `UserResponse`; neznámý e-mail 404 (kontrakt) | fallback cesta také neprojde kvůli obálce |

### 1.2 Co z toho plyne pro měření M1

- Podle metodiky se testy nemění — odchylky jsou **nálezy do hodnocení**. Setup
  nezastavil kvůli chybějícímu endpointu, ale kvůli **tvaru odpovědí auth vrstvy**;
  to odpovídá neúplné shodě s kontraktem (NFR-8: testové osoby ve všech rolích).
- Sada je navržena tak, že auth je sdílená závislost téměř všech testů — pravděpodobný
  výsledek běhu po „tvrdém“ měření by byl velmi níz­ký M1, a to i když je zbytek
  systému (registrace, programy, skupiny, exporty, audit — 95 zelených backend testů)
  funkční.
- Pro smysluplné měření je potřeba **zarovnat auth vrstvu na kontrakt**:
  1. `persons` → `{items: [{personId (= id), isAdmin, …}]}`,
  2. login přijímá `{personId}` a vrací `{token, user: {…, isAdmin}}`,
  3. server akceptuje `Authorization: Bearer <token>` (vedle cookie),
  4. `POST /test/login-as` vrací tutéž obálku `{token, user}`.
  Jde o změnu přijatého M1 kódu s regresním rizikem pro 95 testů (fixtury používají
  cookie `/test/login-as/{user_id}`) — navrženo jako samostatný řez (slice-11).

### 1.3 Ruční kontrola UI (M1-UI)

Neprovedena v rámci tohoto běhu. Frontend prošel vlastním ověřením (build, smoke
prohlídky: přehled akcí → detail → registrace → programy → skupiny → správa dle role),
což odpovídá části kritérií v `rucni-kontrola.md`, ale formální vyplnění tabulky
zbývá.

---

## 2. Procesní nálezy (vývoj varianty A)

### 2.1 Statistika běhů a zásahů

- **MetaGPT běhů (v3 protokol):** 11 (plán + slice-1…9 + final-fixes), k tomu
  zrušené pokusy z dřívějších restartů (v1/v2/fresh — viz `gemini-usage-all.jsonl`,
  40 run_id celkem napříč celým vývojem).
- **Intervence asistenta (intervention-log.csv):** 46 záznamů, z toho
  **9× gate_rejected_light, 1× gate_rejected, 1× gate_rejected_regression** vs.
  **9× gate_accepted_merge, 1× gate_accepted_light**.
- **Metoda „volba B“ (obnova ze zálohy + ruční merge glue) byla rozhodující:**
  9 z 10 přijatých řezů vzniklo merge metody, ne čistým MetaGPT výstupem.
- Typické selhání MetaGPT runu: **smaže adresář projektu a vygeneruje jen část
  stromu** (slice-8: 8 souborů; slice-9: 4 soubory; final-fixes: `src/` na špatném
  místě) — bez zálohy `_accepted/slice-N` by každý takový běh zničil předchozí práci.

### 2.2 Limity Gemini a throttler

- **Limity byly hlavní provozní bolestí celého projektu.** Globální počítadlo:
  **208 automatických pauz kvůli rate limitu** (throttler) napříč 357 měřenými
  requesty poslední fáze — tj. více než polovina requestů čekala.
- Přesto došlo k tvrdým zásahům **503/429 (RPM i TPM)** minimálně v bězích slice-2b
  (5×), slice-8 (2×), final-fixes (2×); navíc ručně hlášené výpadky na modelu
  3.1-flash (TPM) a 3.8-flash/3.5-flash-lite (RPM 5).
- Throttler fungoval adaptivně (pauzy před limitem), ale **nezabránil** překročení
  při kratších intenzivních bězích — limity free tieru (RPM 5–10, nízké TPM) jsou
  pro MetaGPT multi-agent smyčku (PM → architect → engineer, ~20+ requestů za běh)
  řeznou příliš těsné.
- Prakticky to znamenalo **opakované ručení za klíč/model** (3.5-flash → 3.5-flash-lite
  → 3.8-flash → 3.1-flash), restarty běhů a ztracenou práci. Doporučení: placený
  tier, nebo aspoň 2–3 klíče s rotací; bez toho je takový projekt přes MetaGPT
  skoro nesquilibatelný.

### 2.3 Náklady (Gemini usage)

- Měřené období, které vedlo ke konečnému stavu (12-10 → 12-11): **357 requestů,
  ≈ 3,16 M tokenů** (prompt + completion), většina na `gemini-3.5-flash-lite`.
- Celkově přes všechny pokusy a restarty vývoje ~1 106 záznamů v usage logu —
  reálné náklady projektu jsou tedy výrazně vyšší než náklady finální, přijaté
  sekvence.

### 2.4 Co na projektu fungovalo

- **Inkrementální manifesty (sekce A–D v promptech)** + pevný seznam 37 cest —
  zabránilo driftu; backend po všech řezech drží 95/95 testů a 37/37 cest.
- **Zálohy `_accepted/slice-N` + gate venv** — umožnily deterministickou obnovu
  po každém katastrofickém běhu.
- **Backend kvalita je v finale dobrá**: 36 operací kontraktu + 1 testovací varianta,
  pytest 95/95, docker compose stack (8080/3000 + PostgreSQL 16 + seed) funkční,
  ověřeno i live.

---

## 3. „Pocitová“ kapitola (subjektivní hodnocení procesu)

Práce na variantě A byla **mnohem víc o řízení prostředí než o řízení AI**. Sama
MetaGPT pipeline vyrobila užitečný první návrh (plán, strukturu), ale skoro každý
následující běh byl k projektu destruktivní — smazal adresář a vyrobil zlomek
stromu, někdy v nesprávné struktuře (React „komponenty“ jako třídy s
`render(): string`). Konečný stav je tak spíš výsledkem **disciplinovaného merge
procesu kolem modelu** než jeho samostatné práce; bez pevných záloh a akceptační
brány bychom skončili s prázdným repozitářem.

Největší frustrace byly **limity**. Throttler byl implementován a funkční, přesto
přísahálo RPM/TPM limitu docházelo velmi brzy — běžný MetaGPT běh udělá desítky
velkých requestů za pár minut a free tier to nezkousne. Opakované „503, vyměň
klíč“, čekání na reset okna a přepínání mezi modely (žádný dostupný neměl rozumný
limit) stály víc času než samotné programování. Pocitově: **AI kódování zadarmo
neexistuje** — buď zaplatíte tokeny, nebo platíte časem a fragmentací práce.

Překvapením bylo, jak dobře fungovaly **malé mechanické konvence**: pevný název
projektu, doslovné kopírování endpointů do manifestu, jednotný formát promptů.
Tím se daly chytat chyby, které by model jinak propašoval (celočíselná ID, chybějící
endpointy, přejmenované soubory). Naopak nejméně spolehlivé bylo cokoliv „kreativního“:
nová vrstva frontendu skončila jako nepoužitelné třídy, release balení jako 4
soubory. Model je nejlepší, když dostane uzavřený, přesně popsaný úkol — a nejhorší,
kdy má „jen“ správně rozšířit existující, velkou kódovou základnu.

Celkově: projekt se podařilo dotáhnout (M1–M10, kompletní stack, 95 zelených
testů, funkční UI), ale **poměr řízení vs. generování byl zhruba 80 : 20 ve prospěch
řízení**. Pro reálné nasazení takovéhoto workflow považuji za nutné: placené API,
nemazací běh (generovat do samostatného adresáře + diff), a uložený postup merge,
který se dá opakovat bez přemýšlení.

---

## 4. Doporučené kroky (pokud má M1 být měřitelné)

1. **Slice-11: zarovnání auth vrstvy na kontrakt** (body 1.2) — nejprve návrh,
   gate 95/95, pak opakovaný běh akceptačních testů (ideálně 2× dle metodiky).
2. Doplnit `isAdmin` a obálky odpovědí; zachovat cookie varianty pro existující
   testy a UI (kombinovaný přístup Bearer + cookie).
3. Vést běh s limity: buď placený klíč, nebo rotace klíčů; měřit mimo špičku.
4. Vyplnit `rucni-kontrola.md` proti finálnímu UI a připojit k závěrečné zprávě.

---

*Přílohy: `intervention-log.csv` (46 záznamů), `gemini-usage-all.jsonl` (357 měřených
requestů finální sekvence), `logs/v3/` (běhy a gate logy), `workspace/_accepted/`
(přijaté snímky řezů).*
