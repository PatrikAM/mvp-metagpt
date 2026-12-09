# Šablona: doplň <...> ze SCHVÁLENÉHO plánu (kopírování, ne plánování) a ulož jako prompt-slice-k.md

Pokračuj ve vývoji existujícího projektu MVP registračního systému akcí pro Junák – český skaut, z. s. Projekt je v pracovním adresáři; specifikace `user-stories.md` a `openAPI.yaml` (závazný API kontrakt) jsou připojeny na konci tohoto zadání.

## Zadání tohoto přírůstku

Implementuj **pouze vertikální řez `<SLICE-k: název řezu ze schváleného plánu>`**:

- Pokryté příběhy: `<US-Fx.y, US-Fx.y, ...>` (výhradně tyto; nic z pozdějších řezů neimplementuj).
- Pokryté endpointy z `openAPI.yaml`: `<seznam cest>` — dodrž přesně cesty, metody, názvy polí, stavové kódy a chybové kódy `ErrorCode` z kontraktu.
- Řez musí být end-to-end: DB migrace + backend + frontend v češtině (včetně nových obrazovek) + automatizované testy v pytest pokrývající akceptační kritéria zmíněných příběhů + spustitelný výsledek.

## Technické závazky

- Stav projektu po předchozích řezech je výchozí bod; měň jen to, co řez vyžaduje, existující testy musí zůstat zelené.
- Backend: Python 3.11+, FastAPI, SQLAlchemy/SQLModel, Pydantic v2, Alembic, PostgreSQL 16+, API na `http://localhost:8080/api/v1`.
- Frontend: React 18+, TypeScript, Vite, TailwindCSS, UI v češtině, responzivní, WCAG A/AA (labely formulářových polí, sémantické HTML, ovládání klávesnicí, kontrast).
- RBAC a pravidlo nezletilých vždy kontroluj na serveru. Žádná citlivá data (zdravotní údaje, klíče) v logách.
- Testy: pytest (unit i integrační), neinteraktivně, návratový kód 0; udrž pokrytí ≥ 70 % řádků / 60 % větví; `ruff` bez chyb.
- Aktualizuj `docs/ARCHITECTURE.md`, `docs/ADR.md`, `docs/RTM.md`, `docs/README.md` o části týkající se tohoto řezu (RTM: namapuj `US-Fx.y` tohoto řezu na backend, frontend a testy).

## Omezení

- Neimplementuj příběhy a endpointy patřící do pozdějších řezů schváleného plánu.
- Neměň obsah specifikací. Neměň již schválené chování z předchozích řezů, pokud zadání tohoto řezu výslovně nevyžaduje úpravu.
- Volitelné příběhy Could (US-X.1, US-X.2) se neimplementují.

## Přijetí řezu

Řez je hotový, když: (1) všechny nové i původní testy procházejí, (2) implementované endpointy odpovídají `openAPI.yaml`, (3) nové obrazovky jsou v češtině a splňují přístupnost, (4) dokumentace je doplněná.
