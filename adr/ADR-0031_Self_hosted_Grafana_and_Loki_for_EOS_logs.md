# ADR-0031 - Grafana a Loki na serveri EOS pre logy a audit

**Status:** Draft  
**Date:** 2026-11-29  
**Decided by:** Software Architect (IT strana projektu)  

## Context

EOS na serveri zapisuje prevádzkové a auditné udalosti do journald (`scripts/audit.py`, `docs/manual/SERVER.md` krok 9). Jeden riadok má tvar `ÚROVEŇ logger: udalosť kľúč=hodnota`, napr. `INFO eos.audit: mail.send quote=… result=ok`. Do logu nejde text e-mailu ani rozhovoru, adresa zákazníka, heslo ani kľúč. Obsahuje však login zamestnanca, adresu jeho schránky a ID ponúk.

`journalctl` a `grep` stačia na hľadanie, ale nedajú prehľad v čase (odoslané ponuky, tokeny chatu, chyby API) ani upozornenie, keď sa niečo pokazí. Software Architect chce Grafanu s Loki a rozhodol 2026-11-29: **na vlastnom serveri, nie Grafana Cloud**, aby logy ostali tam, kde sú ostatné údaje EOS.

Grafana, Loki a Grafana Alloy nie sú v `TECH_STACK.md`. Nie sú to závislosti Pythonu ani súčasť kódu EOS, ale nové nástroje na serveri, preto toto ADR.

## Decision

Návrh:

1. **Tri služby na tom istom serveri ako EOS**, z oficiálneho APT repozitára Grafana Labs (`apt.grafana.com`), každá ako služba systemd pod vlastným používateľom balíka. **Bez Dockeru:** publikovaný port kontajnera obchádza `ufw` (`docs/handoff/2026-11-18_server-bezpecnost.md`).
   - **Grafana Alloy** číta journald iba pre `eos-ui.service` (neskôr podľa potreby `cloudflared` a `tailscaled`) a posiela riadky do Loki. Promtail sa nepoužije, Grafana Labs ho nahradila Alloy.
   - **Loki** v režime jedného procesu s úložiskom na lokálnom disku.
   - **Grafana OSS** na prehľady a upozornenia.
2. **Iba súkromne cez Tailscale.** Loki počúva na `127.0.0.1:3100` (gRPC `127.0.0.1:9095`), Grafana na `127.0.0.1:3000`. Grafanu sprístupní `tailscale serve --bg --https=8443 3000`. Pravidlá prístupu v Tailnete pustia port 8443 iba Software Architectovi. **Grafana nikdy nejde cez Cloudflare Tunnel ani na verejný port.** Grafana má vlastné prihlásenie (silné heslo správcu v správcovi hesiel), registrácia a anonymný prístup sú vypnuté.
3. **Spracovanie riadkov v Alloy:** regulárny výraz oddelí `level`, `logger` a `event`, ďalšie polia `kľúč=hodnota` sa prečítajú ako logfmt. Ako **štítky** (labels) idú iba polia s malým počtom hodnôt: `level`, `logger`, `event`, `result`. Login, ID ponuky a Message-ID ostávajú v texte riadku, nie v štítkoch.
4. **Uchovanie 90 dní** v Loki, rovnako ako journald (`SERVER.md` krok 9). Logy nie sú v záloze `restic`. Ide o prevádzkový záznam, nie údaje EOS; journald ostáva záložný zdroj.
5. **Konfigurácia v gite:** súbory Alloy, Loki a Grafany (zdroj dát, prehľad, pravidlá upozornení) v novom priečinku `ops/monitoring/` bez tajomstiev. Inštaláciu a obnovu popíše nová časť `SERVER.md`.
6. **Prvý prehľad a upozornenia:**
   - prehľad: odoslané ponuky podľa výsledku, odpovede chatu a tokeny za deň, chyby Claude API podľa statusu, zlyhania Gmailu, odmietnuté formuláre a požiadavky Cloudflare Access,
   - upozornenia: `mail.send result=unclear` alebo `not_sent`, chyba Claude API 401 alebo 429, opakované `gmail.connect result=login_failed`, pád alebo reštart služby `eos-ui` (správy systemd o jednotke). Ticho v logu samo osebe nie je chyba, audit zapisuje iba udalosti.
7. **Obmedzenie zdrojov** v systemd: Loki `MemoryMax=512M`, Grafana `256M`, Alloy `256M`. Na server s 2 GB RAM, kde EOS má `MemoryMax=1G`, je to na hrane. Odporúčaný server má 4 GB.

Implementácia začne až po schválení tohto ADR a po základnom nasadení EOS (`SERVER.md` kroky 1–9).

## Alternatives Considered

| Možnosť | Dôvod, prečo nie |
| --- | --- |
| Iba journald (dnešný stav) | Funguje a ostáva ako záloha. Nedáva prehľad v čase ani upozornenia. |
| Grafana Cloud | Menej práce, logy aj pri výpadku servera. Login zamestnancov a adresy schránok by však odišli k ďalšej firme. Software Architect zvolil vlastný server. |
| Loki a Grafana v Dockeri (Compose) | Ľahšia aktualizácia, ale publikovaný port obchádza `ufw` a pribudne Docker ako ďalšia vrstva na serveri. |
| Promtail namiesto Alloy | Grafana Labs ho ukončuje, nástupca je Alloy. |
| Prometheus a metriky v kóde EOS | Treba nový kód a závislosť v EOS. Udalosti z logu na začiatok stačia. |
| Grafana cez Cloudflare Access | Ďalšia verejná adresa a ďalšie pravidlo Access. Logy vidí iba správca, Tailscale stačí. |

## Consequences

Software Architect má prehľad a upozornenia bez zmeny kódu EOS. Na serveri pribudnú tri služby, repozitár APT a jeden port v Tailnete. Aktualizácie Grafany treba zaradiť do automatických aktualizácií (`unattended-upgrades` s pôvodom `apt.grafana.com`). Do `TECH_STACK.md` pribudne časť o nástrojoch na serveri.

## Risks

- **Grafana je ďalšia webová aplikácia s vlastným prihlásením.** Bezpečnostné chyby Grafany sa objavujú pravidelne. Chráni ju to, že je iba v Tailnete a iba pre správcu, a automatické aktualizácie.
- **Pamäť a disk.** Na malom serveri môže Loki pri dotaze na dlhé obdobie siahnuť po pamäti EOS. Riešia to limity v systemd a menší rozsah dotazov, nie odstránenie limitu EOS.
- **Kam pôjdu upozornenia, nie je rozhodnuté.** E-mail cez Gmail SMTP by bol ďalšie heslo aplikácie na serveri (pozri otvorené rozhodnutie o hesle Gmailu). Možnosti: e-mail, Telegram, ntfy, alebo iba prehľad bez upozornení. Rozhodne Software Architect pred implementáciou.
- **Logy sú osobné údaje zamestnancov** (login, schránka). Ostávajú na serveri 90 dní. Ak sa zmení rozsah logu, treba skontrolovať, či do Loki nejde nič z textu správ.

## Related Documents

- `docs/manual/SERVER.md` (krok 9 Logy a audit)
- `docs/handoff/2026-11-18_server-bezpecnost.md`
- `scripts/audit.py`
- `adr/ADR-0025_Quotes_orders_and_Gmail_in_EOS_UI_on_server.md`
- `adr/ADR-0030_Cloudflare_Access_identity_for_EOS_on_server.md`
- `TECH_STACK.md`

## Review Date

Po prvom mesiaci prevádzky EOS na serveri.
