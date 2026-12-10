#!/usr/bin/env python
"""Spustí MetaGPT software-company tým s modelem přiřazeným podle role.

Role-model routing (z metagpt_gemini.env):
  GEMINI_MODEL_PLANNING — ProductManager, Architect, ProjectManager, QaEngineer
  GEMINI_MODEL_CODE     — Engineer (generování kódu)

RPM limity podle modelu nastaví do prostředí (throttler je čte per volání).

Použití:
  python run_team.py "IDEA" [--n-round 5] [--no-tests] [--run-id ID] [--dry-run]
"""

import argparse
import copy
import datetime
import os
import re
import sys

# --- před importem metagpt: ochránit se proti namespace-shadowing ---
# (artefakty běhu MetaGPT tvoria adresář ./metagpt/ bez __init__.py, který
# by z projektu zastínil skutečný balíček). run_team.py nepotřebuje žádné
# lokální importy, takže adresář skriptu z sys.path úplně vyndáme.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]

import gemini_throttle  # noqa: E402,F401  (aktivuje throttle + usage log)


def load_env(path):
    """Jednoduchý parser .env souboru: KEY=value / KEY="value", bez ohledu na komentáře."""
    vals = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            value = value.strip().strip('"').strip("'")
            value = value.replace("$SCRIPT_DIR", _HERE).replace(
                "$HOME", os.path.expanduser("~")
            )
            vals[key.strip()] = value
    return vals


def main():
    parser = argparse.ArgumentParser(description="MetaGPT team s modelem dle role")
    parser.add_argument("idea", nargs="?", default=None, help="Zadání projektu (nebo --idea-file)")
    parser.add_argument("--n-round", type=int, default=5)
    parser.add_argument("--investment", type=float, default=3.0)
    parser.add_argument("--no-tests", action="store_true", help="Vynechat QaEngineer")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Postav tým, vypiš role→model mapování a skonči (bez LLM volání)",
    )
    parser.add_argument(
        "--run-id", default=None,
        help="Identifikátor běhu do usage logu (GEMINI_RUN_ID). "
             "Výchozí: <slug z zadání>-<časová značka>",
    )
    parser.add_argument(
        "--workdir", default=None,
        help="Existující adresář projektu (SLICE řezy): tým v něm pokračuje "
             "inkrementálně (config.project_path + inc=True), adresář se nemaže. "
             "Bez něj vznikne nový projekt v workspace/<název>.",
    )
    parser.add_argument(
        "--specs", default=None,
        help="Adresář se zmrazenými specifikacemi (user-stories.md, openAPI.yaml). "
             "Obsah se připojí k zadání se značkami '=== <soubor> ==='.",
    )
    parser.add_argument(
        "--idea-file", default=None,
        help="Soubor se zadáním (místo pozičního argumentu). Čte se přímo v Pythonu — "
             "zásadní: předávání přes \"$(cat soubor)\" v shellu ničí obsah — backticky "
             "v promptu shell vykoná jako command substitution a prompt dorazí oklestný.",
    )
    args = parser.parse_args()

    idea = args.idea
    if args.idea_file:
        with open(args.idea_file, encoding="utf-8") as f:
            idea = f.read()

    # run_id pro usage log: čitelný slug z zadání + časová značka, aby byl
    # každý běh v ~/.metagpt/gemini_usage.jsonl jednoznačně dohledatelný
    if args.run_id:
        run_id = args.run_id
    else:
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", idea or "").strip("-").lower()[:40]
        run_id = f"{slug or 'run'}-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    os.environ["GEMINI_RUN_ID"] = run_id

    env = load_env(os.path.join(_HERE, "metagpt_gemini.env"))
    base_model = env.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    planning_model = env.get("GEMINI_MODEL_PLANNING") or base_model
    code_model = env.get("GEMINI_MODEL_CODE") or base_model

    # Limity per model — throttler je čte z prostředí per volání
    def export_limits(model, rpm, rpd, tpm):
        norm = "".join(c if c.isalnum() else "_" for c in model.upper()).strip("_")
        if rpm:
            os.environ[f"GEMINI_RPM_{norm}"] = str(rpm)
        if rpd:
            os.environ[f"GEMINI_RPD_{norm}"] = str(rpd)
        if tpm:
            os.environ[f"GEMINI_TPM_{norm}"] = str(tpm)

    export_limits(
        planning_model,
        env.get("RPM_LIMIT_PLANNING"),
        env.get("RPD_LIMIT_PLANNING"),
        env.get("TPM_LIMIT_PLANNING"),
    )
    export_limits(
        code_model,
        env.get("RPM_LIMIT_CODE"),
        env.get("RPD_LIMIT_CODE"),
        env.get("TPM_LIMIT_CODE"),
    )

    from metagpt.config2 import Config

    base_cfg = Config.default()
    cfg_planning = copy.deepcopy(base_cfg)
    cfg_planning.llm.model = planning_model
    cfg_code = copy.deepcopy(base_cfg)
    cfg_code.llm.model = code_model

    # MetaGPT default max_token=4096 usekává JSON s kódovými diffy (WriteCodePlanAndChange)
    # a běh pak padá na RetryError — zvýšit výstupní rozpočet pro obě skupiny.
    for cfg in (cfg_planning, cfg_code):
        cfg.llm.max_token = 16384

    # Resume existujícího projektu (SLICE řezy): project_path implikuje inc=True,
    # takže PrepareDocuments adresář nesmaže a WritePRD aktualizuje PRD inkrementálně.
    if args.workdir:
        wd = os.path.abspath(os.path.expanduser(args.workdir))
        # První řez začíná v prázdném adresáři — vytvořit, nebladovat.
        os.makedirs(wd, exist_ok=True)
        for cfg in (cfg_planning, cfg_code):
            cfg.project_path = wd
            cfg.project_name = os.path.basename(wd)
            # Validator (check_project_path) se při přiřazení po konstrukci nespustí,
            # inc je proto nutno nastavit explicitně — bez něj by _init_repo adresář smazal.
            cfg.inc = True

    # Zmrazené specifikace připojit ke zadání (role čtou jen obsah promptu, ne soubory)
    if args.specs:
        parts = [idea]
        for fname in ("user-stories.md", "openAPI.yaml"):
            spec_path = os.path.join(args.specs, fname)
            if not os.path.isfile(spec_path):
                sys.exit(f"--specs: chybí soubor {spec_path}")
            with open(spec_path, encoding="utf-8") as f:
                parts.append(f"\n\n=== {fname} ===\n\n{f.read()}")
        idea = "".join(parts)

    from metagpt.roles.architect import Architect
    from metagpt.roles.engineer import Engineer
    from metagpt.roles.product_manager import ProductManager
    from metagpt.roles.project_manager import ProjectManager
    from metagpt.roles.qa_engineer import QaEngineer
    from metagpt.team import Team

    plan_roles = [ProductManager(), Architect(), ProjectManager()]
    for r in plan_roles:
        r.config = cfg_planning

    code_roles = [Engineer(n_borg=5, use_code_review=True)]
    for r in code_roles:
        r.config = cfg_code

    roles = plan_roles + code_roles
    if not args.no_tests:
        qa = QaEngineer()
        qa.config = cfg_planning
        roles.append(qa)

    # Role konstrukce si pri __init__ cachne LLM z globalni konfigurace; nastaveni
    # r.config vraci z cache starou instanci. Je nutne cache vynulovat, aby se
    # LLM vytvorila z role-specific configu (jinak jede vse na vychozim modelu).
    for r in roles:
        r.set_llm(None, override=True)
        assert r.llm.config.model == r.config.llm.model, (
            f"{r.__class__.__name__}: model {r.llm.config.model} != {r.config.llm.model}"
        )
        # Akce role si take cachnou LLM pri __init__ role (z base configu) a
        # _init_action je s override=False nepredefinuje — bez tohoto dobehly
        # planning volani (PRD/design/task, ~25k tokenu) na code modelu.
        for a in r.actions:
            a.set_llm(r.llm, override=True)

    company = Team()
    company.hire(roles)
    company.invest(args.investment)

    if args.dry_run:
        print("Role → model mapování:")
        for r in roles:
            print(f"  {r.__class__.__name__:16} → {r.config.llm.model}")
        print(f"n_round: {args.n_round}, tests: {'off' if args.no_tests else 'on'}")
        print(f"run_id: {run_id}")
        if args.workdir:
            print(f"workdir: {args.workdir} (resume/inc)")
        if args.specs:
            print(f"specs: {args.specs}")
        return

    import asyncio

    company.run_project(idea)
    asyncio.run(company.run(n_round=args.n_round))


if __name__ == "__main__":
    main()
