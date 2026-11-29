# ADR-0030 - Identita cez Cloudflare Access pre EOS na serveri

**Status:** Draft  
**Date:** 2026-11-29  
**Decided by:** Software Architect (IT strana projektu)  

## Context

ADR-0026 viaže funkcie s povolením podľa osoby (chat Claude, Gmail, odoslanie ponuky) na identitu z Tailscale Serve: adresa `https://….ts.net` a hlavička `Tailscale-User-Login`. Cez inú adresu sa tieto funkcie nezobrazia.

Na serveri EOS je okrem Tailscale aj verejná doména za **Cloudflare Tunnel a Cloudflare Access**. Access pustí ďalej iba prihláseného používateľa zo zoznamu a ku každej požiadavke pridá podpísaný token `Cf-Access-Jwt-Assertion` (JWT, RS256). Používateľ chce chat a ostatné funkcie aj cez túto doménu, bez zapínania Tailscale.

Hlavička `Cf-Access-Authenticated-User-Email` sama o sebe nestačí. Pošle ju ktokoľvek, kto sa dostane na port EOS inou cestou (Tailscale, lokálny proces). Dôkazom je iba podpis tokenu kľúčom Cloudflare.

## Decision

Návrh:

1. **Druhý zdroj identity** v `scripts/web/tailnet_identity.py`. `authorized_user` prijme používateľa z Tailscale (bez zmeny) **alebo** z Cloudflare Access. Zoznamy povolení (`EOS_CHAT_USERS`, `EOS_GMAIL_USERS`, `EOS_MAIL_SENDERS`) platia rovnako pre obe cesty. Ten istý e-mail má na oboch cestách tie isté rozhovory a pripojenie Gmailu.
2. **Overenie Cloudflare Access:**
   - požiadavka prišla na `EOS_CF_ORIGIN` (napr. `https://eos.estima.sk`), POST má rovnaký `Origin`, spojenie je z loopbacku (cloudflared beží na tom istom serveri),
   - token z hlavičky `Cf-Access-Jwt-Assertion` má platný podpis RS256 kľúčom z `https://<EOS_CF_ACCESS_TEAM>.cloudflareaccess.com/cdn-cgi/access/certs`,
   - `aud` sa rovná `EOS_CF_ACCESS_AUD` (Application Audience tag aplikácie v Cloudflare), `iss` je adresa tímu, `exp` a `iat` sú povinné a platné,
   - identita je claim `email`. Hlavička s e-mailom sa nepoužije.
   Ak chýba čokoľvek z nastavenia alebo overenie zlyhá, Cloudflare cesta vráti „bez identity“. EOS nespadne a Tailscale funguje ďalej.
3. **Závislosť `PyJWT[crypto]`** ako nová voliteľná skupina `.[cloudflare]` v `pyproject.toml` a záznam v `TECH_STACK.md`. Import je až pri použití. Bez skupiny Cloudflare cesta nefunguje a ostatné EOS áno. Vlastné overovanie RSA podpisu sa nepíše.
4. **Kľúče Cloudflare** si EOS stiahne pri prvej požiadavke a drží ich v pamäti (PyJWKClient, 5 minút, timeout 10 s). Neznámy `kid` vynúti nové stiahnutie, takže výmena kľúčov v Cloudflare nič nerozbije.
5. **Nastavenie servera** v `docs/manual/SERVER.md`: `EOS_CF_ORIGIN`, `EOS_CF_ACCESS_TEAM`, `EOS_CF_ACCESS_AUD`. Hodnoty nie sú tajné.
6. **Testy** s vlastným RSA kľúčom a falošnou sadou kľúčov: platný token, zlý podpis, iný `aud`, iný vydavateľ, expirovaný token, chýbajúci token, falošná hlavička s e-mailom, požiadavka mimo loopbacku, chýbajúce nastavenie.

## Alternatives Considered

| Možnosť | Dôvod, prečo nie |
| --- | --- |
| Iba Tailscale (ADR-0026) | Funguje, ale každý používateľ musí mať zapnutý Tailscale. Používateľ chce doménu. |
| Dôverovať hlavičke `Cf-Access-Authenticated-User-Email` | Dá sa podvrhnúť cez Tailscale alebo lokálny proces. |
| Vlastné overenie RSA v štandardnej knižnici | Kryptografický kód bez knižnice je zbytočné riziko. |
| Vlastné prihlasovanie (Google OIDC) v EOS | Viac kódu a ďalší tajný kľúč. Cloudflare Access prihlásenie už robí. |

## Consequences

Chat, Gmail a odoslanie ponuky fungujú aj cez doménu za Cloudflare Access pre tie isté osoby ako cez Tailscale. Pribudne voliteľná závislosť `PyJWT[crypto]` a tri premenné prostredia. Pri prvej požiadavke po štarte EOS stiahne verejné kľúče z Cloudflare.

## Risks

- Ak niekto v Cloudflare Access rozšíri pravidlo prístupu, dostane sa k EOS viac ľudí. Funkcie s povolením stále chráni zoznam e-mailov v EOS.
- Ak cloudflared nebeží na tom istom serveri (napr. v kontajneri), kontrola loopbacku požiadavku odmietne. Rieši sa zmenou nastavenia tunela, nie oslabením kontroly.
- Výpadok `cloudflareaccess.com` pri prvom stiahnutí kľúčov: funkcie s povolením sa dočasne nezobrazia, Tailscale ide ďalej.

## Related Documents

- `adr/ADR-0026_Confirm_quote_email_and_keep_Claude_sessions_in_EOS.md`
- `adr/ADR-0027_Read_only_EOS_tools_for_Claude_chat.md`
- `docs/manual/SERVER.md`
- `TECH_STACK.md`

## Review Date

Po prvom týždni používania chatu cez doménu.
