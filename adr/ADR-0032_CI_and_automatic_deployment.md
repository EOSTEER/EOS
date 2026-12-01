# ADR-0032 - CI na GitHub Actions, kontrola Claude a automatické nasadenie na server

**Status:** Draft  
**Date:** 2026-11-30  
**Decided by:** Software Architect (IT strana projektu)  

## Context

ADR-0018 určilo, že testy bežia na `unittest` a CI na GitHub Actions. `TECH_STACK.md` §7 to vedie iba ako návrh a v repozitári žiadny workflow nie je. Testy a kontrolu pred commitom (`eos-pre-commit-review`) dnes spúšťa iba ten, kto commituje, a na `main` sa zmena dostane aj bez nich.

EOS beží na serveri ako služba `eos-ui` (`docs/manual/SERVER.md`). Aktualizácia je ručná: prihlásiť sa, `git pull`, `pip install`, reštart. Ručný postup v kroku 7 navyše inštaloval iba `.[ui,import,ai]` bez `.[cloudflare]`.

Bezpečnostný model servera (krok 1a, `docs/handoff/2026-11-18_server-bezpecnost.md`) hovorí, že na verejnej IP nemá byť otvorený žiaden port, ani SSH. Nasadenie cez SSH z GitHubu by tento port potrebovalo, alebo by GitHub musel byť v Tailnete, a v GitHube by ležal kľúč k serveru.

## Decision

Návrh:

1. **Testy pri každom PR a pushi do `main`** (`.github/workflows/tests.yml`):
   - celá sada `unittest` so všetkými voliteľnými závislosťami `.[ui,import,ai,cloudflare]` na Pythone 3.11 (minimum z `pyproject.toml`) a 3.14 (server),
   - výsledok musí byť presne `OK`; preskočený test je chyba (AGENTS.md bod 13, `eos-run-tests`),
   - `python -m scripts.status kontrola` a `python scripts/job_intake.py check` z `eos-pre-commit-review`,
   - jedna kontrola s názvom `tests`, ktorú ochrana vetvy `main` vyžaduje pred merge.
2. **Kontrola Claude pri PR** (`.github/workflows/claude-review.yml`, zadanie `.github/claude-review-prompt.md`):
   - Claude Code prejde zmenu podľa `eos-pre-commit-review` krok 1–3, `eos-run-tests` a `eos-governance-check` a výsledok napíše ako komentár do PR, rozdelený pre Marca (doména) a Robina (technika),
   - do repozitára nič nezapisuje, na nástenku nepíše, necommituje; nové skilly netreba,
   - beží iba pre PR z tohto repozitára (nie z forkov), s kľúčom v secrete `ANTHROPIC_API_KEY`; bez neho sa preskočí,
   - povolené nástroje sú vymenované (čítanie, `git diff/log/show/status`, testy a dve kontroly); token GitHubu nie je v `.git/config`,
   - `VÝSLEDOK: BLOKUJE` označí kontrolu ako neúspešnú, ale nie je povinná pre merge. Rozhoduje človek.
   - Model predvolene `claude-sonnet-5-5`, zmena cez premennú repozitára `CLAUDE_REVIEW_MODEL`.
3. **Nasadenie ťahom zo servera, nie tlačením z GitHubu** (`ops/deploy/`):
   - časovač systemd `eos-deploy.timer` každé 2 minúty spustí `eos-deploy.service` pod používateľom `eos`,
   - pri novom commite v `origin/main` ho skript najprv otestuje v samostatnom priečinku a vlastnom `venv` v `~/.cache/eos-deploy/`, potom `git merge --ff-only`, `pip install -e ".[ui,import,ai,cloudflare]"`, reštart a kontrola, že služba odpovedá,
   - reštart dovolí sudo pravidlo `/etc/sudoers.d/eos-deploy` iba pre `systemctl restart eos-ui.service`,
   - pri zlyhaní ostane bežať doterajšia verzia a skript zapíše správu `blokuje` pre Robina na nástenku (`scripts.status`); ten istý commit sa znova neskúša,
   - skript beží z kópie v `/usr/local/bin` vo vlastníctve roota, zmena v repozitári ho nezmení bez ručnej inštalácie.

## Alternatives Considered

| Možnosť | Dôvod, prečo nie |
| --- | --- |
| Nasadenie cez SSH z GitHub Actions na verejnú IP | Port 22 by musel ostať otvorený do internetu (proti kroku 1a) a súkromný kľúč k serveru by bol v GitHube. |
| GitHub Actions v Tailnete (`tailscale/github-action`) a SSH cez Tailscale | Funguje so zavretým portom, ale treba OAuth klienta Tailscale, tag a pravidlá v Tailnete a stále kľúč v GitHube. Viac nastavenia pre ten istý výsledok. |
| Webhook z GitHubu na server | Server by musel prijímať požiadavky zvonka. |
| Bez testu na serveri, iba podľa zelenej kontroly na GitHube | Server by sa musel pýtať GitHub API na stav kontroly. Test na serveri (~10 s) overí aj presne to prostredie, v ktorom EOS beží. |
| SonarQube / SonarCloud | Vlastný SonarQube je Java + PostgreSQL, teda databázový server, ktorý AGENTS.md bez rozhodnutia zakazuje. Pre malý projekt v Pythone s 389 testami pokryje väčšinu `ruff` (návrh v TECH_STACK), CodeQL v GitHube a kontrola Claude, ktorá pozná pravidlá EOS. Znova zvážiť (SonarCloud) pri ďalších vývojároch. |

## Consequences

- Do `main` sa dostane iba zmena so zelenými testmi, ak správca repozitára zapne ochranu vetvy s povinnou kontrolou `tests`.
- Po merge je nová verzia na serveri do ~2–3 minút bez prihlásenia na server.
- V GitHube nie je žiadny prístup k serveru. Jediný secret je `ANTHROPIC_API_KEY` pre kontrolu Claude.
- Port 22 sa dá zavrieť zvonka podľa kroku 1a bez straty automatizácie.
- Nové súbory: `.github/workflows/tests.yml`, `.github/workflows/claude-review.yml`, `.github/claude-review-prompt.md`, `ops/deploy/` (skript a dve jednotky systemd). `SERVER.md` krok 7 popisuje inštaláciu. Žiadna nová závislosť Pythonu.

## Risks

- **Server sťahuje kód, ktorý sám spustí.** Kto vie zapísať do `main`, vie spustiť kód na serveri. Platí to aj dnes pri ručnom `git pull`. Chráni to ochrana vetvy (iba cez PR so zelenými testmi) a malý počet ľudí s právom zápisu.
- **Repozitár je verejný.** Server ho sťahuje bez prihlásenia. Ak sa zmení na súkromný, server bude potrebovať kľúč na čítanie (deploy key) a CodeQL bude platený.
- **Kontrola Claude stojí peniaze za každý PR a každý ďalší push.** Cena závisí od modelu a veľkosti zmeny, beh obmedzuje `--max-turns 60`. Skutočnú spotrebu ukazuje Claude Console; po prvom mesiaci ju treba vyhodnotiť.
- **Text PR môže obsahovať pokyny pre Claude (prompt injection).** Zadanie ich označí za údaje, nástroje sú obmedzené, token GitHubu Claude nevidí a výsledok nie je povinný pre merge.
- **Nástenka na serveri.** Správy o zlyhaní nasadenia vzniknú iba v priečinku `status/spravy/` na serveri (ako ostatné správy z UI), nie v gite.
- **Neúspešný reštart sa nevracia automaticky.** Ak nová verzia prejde testami, ale po reštarte neodpovedá, ostane nasadená a príde správa. Návrat je pull request s `git revert`.

## Related Documents

- `adr/ADR-0018_Define_target_technology_stack.md`
- `TECH_STACK.md` §7
- `docs/manual/SERVER.md` (krok 1a, krok 7)
- `docs/handoff/2026-11-18_server-bezpecnost.md`
- `.agents/skills/eos-pre-commit-review/SKILL.md`, `eos-run-tests`, `eos-governance-check`

## Review Date

Po prvom mesiaci automatického nasadenia.
