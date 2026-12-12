# EOS na serveri – návod

EOS UI beží na serveri pod používateľom `eos`. Otvoríte ho súkromne cez Tailscale ([ADR-0025](../../adr/ADR-0025_Quotes_orders_and_Gmail_in_EOS_UI_on_server.md)). Voliteľne aj cez doménu za Cloudflare Access ([ADR-0030](../../adr/ADR-0030_Cloudflare_Access_identity_for_EOS_on_server.md), časť „Doména za Cloudflare Access“). Bez Cloudflare Access EOS verejne na internete nie je.

> **Dôležité.** Väčšina stránok EOS (zákazky, výkresy, ponuky, Gmail koncepty, nástenka) nemá vlastné prihlásenie. Kto sa dostane do vášho Tailnetu alebo cez pravidlo Cloudflare Access, vidí ich. Chat a odosielanie e-mailov kontrolujú identitu z Tailscale alebo z podpísaného tokenu Cloudflare (ADR-0026, ADR-0030). Preto platí:
>
> 1. **každý má vlastný Tailscale účet** (nie jeden spoločný),
> 2. v Tailnete sú iba vaše zariadenia a pravidlá prístupu pustia k serveru iba port 443 (krok 4),
> 3. na verejnej IP servera nie je otvorený žiaden TCP port, ani SSH (krok 1a).
> 4. pri doméne za Cloudflare Access je **pravidlo Access jediná ochrana** stránok bez vlastného prihlásenia. Nastav ho podľa kontrolného zoznamu v časti „Doména za Cloudflare Access“.
>
> Podrobné zdôvodnenie: [`docs/handoff/2026-11-18_server-bezpecnost.md`](../handoff/2026-11-18_server-bezpecnost.md).

## 1. Balíky a Tailscale (ako root)

```bash
apt update
apt install -y git python3-venv curl
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up
```

`tailscale up` vypíše odkaz. Otvor ho v prehliadači a prihlás sa **svojím** Tailscale účtom (správca Tailnetu). Brat sa neprihlasuje rovnakým účtom: pozveš ho ako samostatného používateľa (krok 4). Inak by EOS nerozlíšil, kto píše do chatu alebo kto odosiela e-mail. V [admin konzole Tailscale](https://login.tailscale.com/admin/dns) zapni **MagicDNS** a **HTTPS Certificates**.

Názov servera v Tailnete zistíš príkazom:

```bash
tailscale status --json | python3 -c "import json,sys; print(json.load(sys.stdin)['Self']['DNSName'].rstrip('.'))"
```

Vypíše plný názov, napr. `vps.tail1234.ts.net`.

## 1a. Spevnenie servera (ako root)

Rob to **pred** tým, ako na server prenesieš údaje zákaziek. Postup predpokladá Ubuntu 24.04 alebo Debian 12.

**Účet u poskytovateľa servera:** dvojstupňové overenie (aplikácia alebo bezpečnostný kľúč, nie SMS). Automatické snapshoty vypni alebo nech sú šifrované, lebo snapshot je kópia celého disku vrátane zákaziek. Ak poskytovateľ ponúka cloud firewall, nastav v ňom rovnaké pravidlá ako nižšie.

**Používateľ `eos`** bez práv správcu:

```bash
adduser --disabled-password --gecos "" eos
```

**Automatické bezpečnostné aktualizácie:**

```bash
apt install -y unattended-upgrades
dpkg-reconfigure -plow unattended-upgrades
```

**SSH iba kľúčom.** Najprv over, že sa prihlásiš kľúčom, a až potom vypni heslá:

```bash
cat > /etc/ssh/sshd_config.d/10-eos.conf <<'SSH'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
SSH
sshd -t && systemctl reload ssh
```

Na server sa potom prihlasuj ako svoj bežný používateľ so `sudo`, nie ako `root`.

**Firewall: zvonka nič, SSH iba cez Tailscale.** Skôr než zatvoríš verejný port 22, over z iného počítača v Tailnete, že funguje `ssh <tvoj-uzivatel>@vps.tail1234.ts.net`. Keby sa niečo pokazilo, ostáva webová konzola poskytovateľa.

```bash
apt install -y ufw
ufw default deny incoming
ufw default allow outgoing
ufw allow in on tailscale0 to any port 22 proto tcp
ufw allow 41641/udp          # priame spojenie Tailscale (bez neho ide pomalšie cez relé)
ufw enable
ufw status verbose
```

`tailscale serve` (krok 4) beží vo vnútri Tailscale, preto port 443 vo firewalle otvárať netreba.

**Skúška:** z počítača **mimo** Tailnetu `nmap -Pn <verejná-IP-servera>` nesmie ukázať žiaden otvorený TCP port.

## 2. EOS (ako používateľ eos)

```bash
su - eos
cd ~/eos
git fetch origin
git checkout main && git pull
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[ui,import,ai,cloudflare,pdf]'
.venv/bin/python -m unittest discover -s tests
```

Testy majú skončiť `OK`. Ak `python3 -m venv` hlási `ensurepip is not available`, doinštaluj ako root `apt install -y python3-venv` a venv vytvor znova.

## 3. Služba, ktorá beží stále (ako root)

Nahraď `vps.tail1234.ts.net` názvom z kroku 1. Služba beží v obmedzenom režime (sandbox): zapisovať smie iba do `intake/`, na nástenku `status/` a do svojej konfigurácie Gmailu. Zvyšok systému vidí iba na čítanie.

```bash
mkdir -p /home/eos/.config/eos && chown -R eos: /home/eos/.config && chmod 700 /home/eos/.config/eos
mkdir -p /home/eos/eos/intake && chown eos: /home/eos/eos/intake && chmod 700 /home/eos/eos/intake
cat > /etc/systemd/system/eos-ui.service <<'UNIT'
[Unit]
Description=EOS UI
After=network-online.target tailscaled.service

[Service]
User=eos
Group=eos
WorkingDirectory=/home/eos/eos
Environment=EOS_ALLOWED_HOSTS=vps.tail1234.ts.net
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/home/eos/eos/.venv/bin/python -m scripts.web --port 8000
Restart=on-failure
UMask=0077

# sandbox
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=/home/eos/eos/intake /home/eos/eos/status /home/eos/.config/eos
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
RestrictNamespaces=yes
RestrictSUIDSGID=yes
LockPersonality=yes
SystemCallArchitectures=native
CapabilityBoundingSet=
MemoryMax=1G

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now eos-ui
systemctl status eos-ui --no-pager
systemd-analyze security eos-ui --no-pager | tail -1
```

Posledný riadok má ukázať hodnotenie `OK` alebo lepšie. Ak služba po zmene nenaštartuje, `journalctl -u eos-ui -n 50` ukáže, kam chcela zapisovať. Cestu doplň do `ReadWritePaths`, neruš celý sandbox.

## 4. Sprístupnenie v Tailnete (ako root)

```bash
tailscale serve --bg 8000
tailscale serve status
```

**Nikdy `tailscale funnel`.** Funnel by EOS zverejnil na internete pre každého, kto pozná adresu.

EOS potom otvoríš na `https://vps.tail1234.ts.net` z počítača alebo mobilu, na ktorom beží Tailscale s tvojím účtom. Brata pozvi ako samostatného používateľa (admin konzola → Users → Invite). Prihlási sa **svojím** Google alebo iným účtom a nainštaluje si aplikáciu Tailscale.

**Pravidlá prístupu** (admin konzola → Access controls). Server označ tagom `tag:eos` (Machines → server → Edit ACL tags) a pravidlá nastav tak, aby brat smel iba na port 443 servera a ty aj na SSH:

```json
{
  "tagOwners": {"tag:eos": ["tvoj-login@example.org"]},
  "grants": [
    {"src": ["brat-login@example.org"], "dst": ["tag:eos"], "ip": ["tcp:443"]},
    {"src": ["tvoj-login@example.org"], "dst": ["tag:eos"], "ip": ["tcp:443", "tcp:22"]}
  ]
}
```

Loginy nahraď skutočnými. Rovnaké loginy patria do `EOS_CHAT_USERS` a `EOS_MAIL_SENDERS` (časť „Odoslanie ponúk a Claude rozhovory“). V nastaveniach zapni **Device approval**, aby sa nové zariadenie nepridalo bez tvojho súhlasu. Pre server vypni **Key expiry**, pre notebooky a mobily ho nechaj zapnutý.

**Skúška:** z mobilu bez Tailscale sa adresa nenačíta. Z bratovho zariadenia sa EOS načíta, ale `ssh` na server nie.

## 5. Gmail

V EOS otvor **Ponuky → Pripojiť Gmail**, zadaj e-mail a heslo aplikácie. Postup, ako ho získať, je priamo na stránke. Pripojenie robí vlastník Gmailu sám. Heslo sa uloží iba na serveri v `/home/eos/.config/eos/gmail.json`.

## 6. Prenos údajov z EOS Zákazky (claude.ai)

Súbor exportu skopíruj na server (napr. cez `scp` v Tailnete) a naimportuj:

```bash
su - eos
cd ~/eos
.venv/bin/python -m scripts.prevadzka import ~/eos-zakazky-export.json
```

Opakovaný import existujúce záznamy nemení; `--prepisat` ich prepíše.

## 7. Aktualizácia

### Automaticky po merge do `main` ([ADR-0032](../../adr/ADR-0032_CI_and_automatic_deployment.md), Draft)

Server sa každé 2 minúty pozrie, či je na GitHube v `main` nový commit. Ak áno, `ops/deploy/eos-deploy.sh`:

1. otestuje nový commit v samostatnom priečinku (`~/.cache/eos-deploy/`) celou sadou; preskočený test sa počíta ako chyba,
2. až potom posunie `~/eos` dopredu (iba fast-forward, nikdy `reset`),
3. doinštaluje závislosti, reštartuje `eos-ui` a overí, že odpovedá.

Pri zlyhaní beží ďalej doterajšia verzia a na nástenke (**Stav**) pribudne správa pre Robina so závažnosťou `blokuje`. Ten istý commit sa znova neskúša, oprava príde ďalším pull requestom.

GitHub sa na server nepripája a nepotrebuje žiadne heslo ani kľúč. Repozitár je verejný, server ho sťahuje cez HTTPS. Preto môže ostať port 22 zavretý zvonka (krok 1a).

Inštalácia (ako root, raz). Nahraď `vps.tail1234.ts.net` rovnakým názvom ako v `EOS_ALLOWED_HOSTS` (krok 3):

```bash
install -m 755 /home/eos/eos/ops/deploy/eos-deploy.sh /usr/local/bin/eos-deploy
install -m 644 /home/eos/eos/ops/deploy/eos-deploy.service /home/eos/eos/ops/deploy/eos-deploy.timer /etc/systemd/system/
sed -i 's/vps.tail1234.ts.net/<tvoj-nazov>.ts.net/' /etc/systemd/system/eos-deploy.service
echo 'eos ALL=(root) NOPASSWD: /usr/bin/systemctl restart eos-ui.service' > /etc/sudoers.d/eos-deploy
chmod 440 /etc/sudoers.d/eos-deploy && visudo -cf /etc/sudoers.d/eos-deploy
systemctl daemon-reload
systemctl start eos-deploy.service && journalctl -u eos-deploy -n 20 --no-pager
systemctl enable --now eos-deploy.timer
systemctl list-timers eos-deploy.timer --no-pager
```

Sudo pravidlo dovolí používateľovi `eos` iba reštart služby `eos-ui`, nič iné.

**Automatické vyťaženie výkresov (ADR-0034)** používa ten istý API kľúč ako chat (`anthropic_key` v službe `eos-ui`) a model z `EOS_AI_MODEL` alebo `EOS_CLAUDE_MODEL`. Predvolené povolenie AI pre nové zákazky vypneš v službe `eos-ui` riadkom `Environment=EOS_AI_PREDVOLENE=0`.

**Zakrytie pečiatky (ADR-0039)** je povinné a potrebuje `.[pdf]`. Do Claude ide iba obrázok strany so zakrytou pečiatkou, a to až po potvrdení človekom pri zákazke. Bez `.[pdf]` sa výkres do AI neodošle. Vypnúť ho (a posielať pôvodný PDF) sa dá iba výslovným rozhodnutím Software Architecta: `Environment=EOS_ZAKRYTIE_PECIATKY=0`.

**Lehota platnosti ceny materiálu** (stránka Ceny, spoločný dotazník otázka 28) je predvolene 60 dní; iná hodnota: `Environment=EOS_CENA_PLATNOST_DNI=90`.

**Oprávnenia (spoločný dotazník, otázky 28, 41, 52).** Kto smie čo meniť, je nastavenie firmy. Každé oprávnenie je zoznam e-mailov (prihlásenie cez Tailscale alebo Cloudflare Access) oddelený čiarkou. Kým riadok nie je nastavený, zmenu smie každý prihlásený.

```ini
[Service]
Environment=EOS_MATERIAL_PRICES=nakupca@firma.sk          # meniť ceny materiálu (stránka Ceny)
Environment=EOS_ACTUAL_TIMES=majster@firma.sk,predajca@firma.sk   # zapisovať skutočné časy operácií
Environment=EOS_LASER_APPROVERS=...                        # schvaľovať laserové diely na výrobu
Environment=EOS_LASER_RATES=...                            # meniť laserové sadzby a profily
```

Zoznam je v `scripts/web/tailnet_identity.py` (`PERMISSIONS`).

**Po ADR-0035 (výrezy výkresov) treba `.[pdf]`.** Kópia skriptu v `/usr/local/bin` z doby pred ADR-0035 ho neinštaluje a nový commit by odmietla pre preskočený test. Raz zopakuj prvý príkaz `install` vyššie alebo pridaj do `eos-deploy.service` riadok `Environment=EOS_DEPLOY_EXTRAS=ui,import,ai,cloudflare,pdf`.

Skript beží z kópie v `/usr/local/bin`, ktorá patrí rootovi. Zmena `ops/deploy/` v repozitári sa preto na server nedostane sama: po jej merge zopakuj prvé dva príkazy `install`. Je to zámer, chybný commit tak nepokazí samotné nasadzovanie.

| Čo chceš | Príkaz (ako root) |
| --- | --- |
| čo sa dialo | `journalctl -u eos-deploy -n 50 --no-pager` |
| výsledok testov posledného pokusu | `cat /home/eos/.cache/eos-deploy/test.log` |
| pozastaviť automatické nasadenie | `systemctl stop eos-deploy.timer` (zapnúť: `start`) |
| skúsiť zlyhaný commit znova (napr. po výpadku siete) | `rm /home/eos/.cache/eos-deploy/failed && systemctl start eos-deploy.service` |

Na návrat k predchádzajúcej verzii slúži pull request s `git revert`, nie zásah na serveri.

### Ručne

```bash
su - eos -c 'cd ~/eos && git pull --ff-only && .venv/bin/python -m pip install -e ".[ui,import,ai,cloudflare,pdf]"'
systemctl restart eos-ui
```

## 8. Záloha (ako root, raz denne)

Záloha obsahuje dôverné údaje zákaziek a rozhovory s Claudom. Preto je **šifrovaná** a uložená **mimo** poskytovateľa servera. Kópia na tom istom serveri nepomôže, keď server zmizne.

Postup s nástrojom `restic` (balík systému, nie závislosť EOS). Cieľ `RESTIC_REPOSITORY` je úložisko mimo servera, napr. `sftp:zaloha@iny-pocitac:/eos` alebo S3 bucket u iného poskytovateľa.

```bash
apt install -y restic
install -d -m 700 /root/.eos-zaloha
cat > /root/.eos-zaloha/env <<'ENV'
RESTIC_REPOSITORY=sftp:zaloha@iny-pocitac:/eos
RESTIC_PASSWORD_FILE=/root/.eos-zaloha/heslo
ENV
openssl rand -base64 32 > /root/.eos-zaloha/heslo
chmod 600 /root/.eos-zaloha/env /root/.eos-zaloha/heslo
set -a; . /root/.eos-zaloha/env; set +a; restic init
echo '15 2 * * * root set -a; . /root/.eos-zaloha/env; set +a; restic backup -q /home/eos/eos/intake /home/eos/.config/eos && restic forget -q --keep-daily 14 --keep-monthly 6 --prune' > /etc/cron.d/eos-zaloha
```

**Heslo zálohy** (`/root/.eos-zaloha/heslo`) si hneď ulož aj do svojho správcu hesiel. Bez neho sa záloha nedá obnoviť.

Ak si predtým používal zálohu cez `tar` do `/home/eos/zalohy`, staré nešifrované súbory po prvej úspešnej záloze `restic` zmaž (`rm -r /home/eos/zalohy`). Pre cieľ `sftp:` potrebuje `root` SSH kľúč k cieľovému počítaču.

**Raz za mesiac skúšobná obnova** do dočasného priečinka: `restic restore latest --target /tmp/skuska-obnovy` a kontrola, že sa súbory dajú otvoriť. Potom `/tmp/skuska-obnovy` zmaž.

## 9. Logy a audit (ako root)

EOS zapisuje prevádzkové a auditné udalosti do journald (`scripts/audit.py`). Jeden riadok = jedna udalosť `udalosť kľúč=hodnota`:

| Udalosť | Kedy | Čo obsahuje |
| --- | --- | --- |
| `mail.send` | odoslanie ponuky | ID ponuky, odosielateľ, Message-ID, `result=ok`, `rejected`, `unclear` alebo `not_sent` |
| `chat.reply` | odpoveď Clauda v paneli | login, model, výsledok, trvanie v ms, počet požiadaviek a tokenov |
| `gmail.connect` | zlyhané pripojenie Gmailu | schránka, `login_failed` alebo `unreachable` |
| `post.rejected` | formulár z cudzej stránky | dôvod a hostiteľ cudzej stránky |
| `WARNING scripts.ai.chat_client` | chyba Claude API | typ chyby, HTTP status, `request_id` |
| `WARNING scripts.web.tailnet_identity` | odmietnutá požiadavka alebo token Cloudflare Access | dôvod odmietnutia, typ chyby tokenu, skrytý e-mail mimo zoznamu |

Do logu nejde text e-mailu ani rozhovoru, adresa ani meno zákazníka, heslo, API kľúč ani token. Prístupový log Uvicornu je zámerne vypnutý, lebo adresy stránok obsahujú čísla zákaziek a hľadané výrazy. Úroveň mení `Environment=EOS_LOG_LEVEL=WARNING` v drop-in (predvolene `INFO`).

Obmedz veľkosť a dobu uchovania logov:

```bash
mkdir -p /etc/systemd/journald.conf.d
cat > /etc/systemd/journald.conf.d/eos.conf <<'CONF'
[Journal]
Storage=persistent
SystemMaxUse=500M
MaxRetentionSec=90day
CONF
systemctl restart systemd-journald
```

Užitočné príkazy:

```bash
journalctl -u eos-ui -n 100 --no-pager                       # posledné udalosti
journalctl -u eos-ui --since today | grep 'eos.audit: mail.send'  # dnešné odoslania
journalctl -u eos-ui --since '7 days ago' | grep -c 'chat.reply'  # počet odpovedí chatu za týždeň
journalctl -u eos-ui -p warning --since yesterday             # chyby a varovania
```

Raz za týždeň pozri varovania. `mail.send … result=unclear` znamená, že výsledok odoslania nie je istý: over v Gmaile priečinok Odoslané podľa Message-ID. Opakované `gmail.connect … login_failed` alebo `post.rejected` od neznámeho hostiteľa môže znamenať pokus o zneužitie.

## Riešenie problémov

| Príznak | Príčina a riešenie |
| --- | --- |
| „Požiadavka z inej stránky bola odmietnutá“ | `EOS_ALLOWED_HOSTS` v službe nesedí s adresou v prehliadači. Oprav a `systemctl restart eos-ui`. |
| Stránka sa neotvorí | `systemctl status eos-ui`, `journalctl -u eos-ui -n 50`, `tailscale serve status`. |
| Gmail: prihlásenie zlyhalo | Heslo aplikácie (nie heslo účtu), zapnuté dvojstupňové overenie a IMAP v nastaveniach Gmailu. |
| Chat: „Claude nevrátil odpoveď“ | `journalctl -u eos-ui -p warning -n 20` ukáže typ chyby a status: 401 zlý kľúč, 404 model nie je dostupný vo workspace, 429 limit, 529 preťaženie. Potom skúška API nižšie. |

## Odoslanie ponúk a Claude rozhovory

Funkcie podľa ADR-0026 sa zapínajú až nastavením služieb a zoznamov e-mailov. Použi
prihlasovacie adresy, ktoré Tailscale Serve posiela v `Tailscale-User-Login`.
Z backendu nechaj prístup iba cez `127.0.0.1`, pred EOS musí byť priamo
súkromný Tailscale Serve. Pri štarte cez `python -m scripts.web` je spracovanie
forwarded hlavičiek v Uvicorne vypnuté. Pri vlastnom štartovacom príkaze nastav
`--no-proxy-headers`.

Do existujúceho environment súboru služby alebo systemd drop-in doplň:

```ini
EOS_SERVE_ORIGIN=https://vps.example-tailnet.ts.net
EOS_MAIL_SENDERS=majitel@example.org,brat@example.org
EOS_CHAT_USERS=majitel@example.org,brat@example.org
EOS_NASTENKA_AUTORI=majitel@example.org:robino,brat@example.org:marco
EOS_CLAUDE_MODEL=MODEL_Z_CLAUDE_CONSOLE
```

V drop-in použi formát `Environment="NÁZOV=hodnota"` v sekcii `[Service]`.
Nahraď príkladové adresy skutočnými loginmi. Do `EOS_MAIL_SENDERS` zahrň iba osoby,
ktoré majú odosielať zo spoločnej Gmail schránky. Prázdny zoznam funkciu vypína.

Pre chat nainštaluj existujúce voliteľné závislosti `.[ui,ai]`. Firemný API kľúč
ulož **zašifrovaný** cez `systemd-creds` (systemd 250 a novší, Ubuntu 24.04 aj Debian 12 ho majú).
Kľúč zadáš z klávesnice, takže neostane v histórii príkazov ani v čitateľnom súbore:

```bash
mkdir -p /etc/credstore.encrypted
systemd-ask-password -n "Claude API kľúč:" | systemd-creds encrypt --name=anthropic_key - /etc/credstore.encrypted/anthropic_key
```

A v sekcii `[Service]` služby (drop-in) doplň `LoadCredentialEncrypted=anthropic_key`. EOS si kľúč
prečíta z `$CREDENTIALS_DIRECTORY/anthropic_key`. Nepoužívaj `ANTHROPIC_API_KEY` v environment súbore:
premenné prostredia vidí každý proces služby a ľahko sa dostanú do logu.

V Claude Console daj kľúču **samostatný workspace** (napr. `EOS`) s **mesačným limitom výdavkov**
a upozornením pri polovici limitu. EOS zatiaľ nemá vlastný limit na používateľa, takže limit vo workspace
je jediná poistka proti nečakanému účtu. Vyber model dostupný v tomto workspace. EOS ho číta
z `EOS_CLAUDE_MODEL`. Pri podozrení na únik kľúč v Console zmaž, vytvor nový, zopakuj
`systemd-creds encrypt` a `systemctl restart eos-ui`.

**Výber modelu v chate.** `EOS_CLAUDE_MODEL` je predvolený model nového rozhovoru. Ďalšie modely, medzi ktorými
si používateľ v paneli prepína, povoľ v `EOS_CLAUDE_MODELS` (čiarkami). Formulár smie poslať iba model z týchto
dvoch premenných, iný EOS odmietne. Rozhovor si zvolený model pamätá. Napríklad:

```ini
[Service]
Environment=EOS_CLAUDE_MODEL=claude-sonnet-5-5
Environment=EOS_CLAUDE_MODELS=claude-haiku-5-5,claude-sonnet-5-5,claude-opus-5-5
```

**Spotreba tokenov.** Pod každou odpoveďou panel ukáže model, vstupné a výstupné tokeny (všetky požiadavky
odpovede vrátane čítania EOS) a odhad ceny. Sekcia **Spotreba** sčíta rozhovory prihláseného používateľa za dnešok
a tento mesiac (UTC). Cena je odhad podľa cenníka v `scripts/ai/chat_client.py` (`MODEL_INFO`); pri novom modeli
alebo zmene cien ho uprav. Presnú sumu za celý workspace ukazuje Claude Console → Usage. Neúspešná odpoveď sa
v paneli nezapočíta, jej tokeny sú iba v auditnom logu (`chat.reply`).

**Hľadanie cien v chate ([ADR-0038](../../adr/ADR-0038_Price_search_tool_in_Claude_chat.md), Draft).** Predvolene
vypnuté. Chat potom vie na požiadanie zistiť ceny na weboch dodávateľov, ktorí sú v EOS → Dodávatelia a majú
vyplnený web. Výsledok je návrh s odkazom, nič sa neukladá. Zapnutie:

```ini
[Service]
Environment=EOS_CHAT_CENY=1
# nepovinné: model hľadania a limity (predvolené hodnoty)
Environment=EOS_AI_MODEL=claude-sonnet-5-5
Environment=EOS_CENY_MAX_SEARCHES=5
Environment=EOS_CENY_MAX_FETCHES=5
Environment=EOS_CENY_ZA_HODINU=10
```

Tokeny hľadania nie sú v paneli spotreby chatu, sú v auditnom logu (`chat.price_search`) a v Claude Console → Usage.

**Ponuky a objednávky v chate ([ADR-0041](../../adr/ADR-0041_Quotes_and_orders_in_Claude_chat_without_customer_names.md), Draft).**
Predvolene vypnuté. Po zapnutí Claude v chate vidí ponuky a objednávky **bez mien a kontaktov zákazníkov** (spoločný
dotazník, otázky 9 a 14): iba vybrané polia, meno zákazníka v texte nahradené „[zákazník]“. Zapnutie:
`Environment=EOS_CHAT_PONUKY=1`.

**Skúška skutočného API** pred ostrou prevádzkou a po zmene kľúča alebo modelu. Príkaz pošle iba pevný
skúšobný text (a pri `--ceny` fiktívny príklad), nikdy údaje zákaziek, a kľúč nevypíše. Na serveri ho
spusti s rovnakým zašifrovaným kľúčom ako službu (model doplň rovnaký ako v drop-in):

```bash
systemd-run --pipe --wait --quiet -p User=eos -p WorkingDirectory=/home/eos/eos \
  -p LoadCredentialEncrypted=anthropic_key -p Environment=EOS_CLAUDE_MODEL=MODEL_Z_CLAUDE_CONSOLE \
  /home/eos/eos/.venv/bin/python -m scripts.ai.overenie_api --nastroje --ceny
```

Lokálne stačí `ANTHROPIC_API_KEY` a `EOS_CLAUDE_MODEL` v prostredí a `python -m scripts.ai.overenie_api`.
Výsledok `všetko prešlo` a návratový kód 0 znamenajú, že kľúč, model, nástroje EOS aj hľadanie cien
fungujú. Pri zlyhaní riadok `WARNING` ukáže typ chyby, status a `request_id`. Skúška stojí niekoľko
centov (pri `--ceny` jedno webové hľadanie).

**Heslo aplikácie Gmailu** (`/home/eos/.config/eos/`) dáva plný prístup k schránke vrátane odosielania.
Je to najcitlivejší údaj na serveri. Leží na disku v čitateľnej podobe s právami 0600. Chráni ho
iba samostatný používateľ `eos`, sandbox služby a SSH iba cez Tailscale. Pri podozrení na prevzatie servera
heslo hneď zruš v Google účte (Zabezpečenie → Heslá aplikácií).
Po zmene systemd konfigurácie použi `sudo systemctl daemon-reload` a
`sudo systemctl restart eos-ui`.

Z účtu povoleného v Tailscale otvor skúšobnú ponuku so svojou testovacou adresou,
v náhľade skontroluj konkrétnu správu a potvrď odoslanie. Na VPS musí byť dostupný
odchádzajúci TCP port 465 na `smtp.gmail.com`. Over aj otvorenie vlastného rozhovoru
na oboch povolených účtoch. História sa ukladá do `intake/_eos/chat/`.

### Doména za Cloudflare Access (ADR-0030, Draft)

Chat, Gmail a odoslanie ponuky fungujú aj cez verejnú doménu za Cloudflare Tunnel a Cloudflare Access.
EOS overí podpis tokenu `Cf-Access-Jwt-Assertion`, hlavičke s e-mailom neverí. Zoznamy `EOS_CHAT_USERS`,
`EOS_GMAIL_USERS` a `EOS_MAIL_SENDERS` platia rovnako ako pre Tailscale. Použi v nich e-maily, ktorými
sa ľudia prihlasujú do Cloudflare Access.

1. Nainštaluj závislosť: `sudo -u eos /home/eos/eos/.venv/bin/python -m pip install -e "/home/eos/eos[ui,ai,cloudflare]"`.
2. V Cloudflare Zero Trust → Access → Applications → aplikácia EOS skopíruj **Application Audience (AUD) Tag**.
   Názov tímu je časť adresy `<tím>.cloudflareaccess.com`. Hodnoty nie sú tajné.
3. Do drop-in služby doplň:

   ```ini
   [Service]
   Environment=EOS_CF_ORIGIN=https://eos.example.sk
   Environment=EOS_CF_ACCESS_TEAM=tim
   Environment=EOS_CF_ACCESS_AUD=AUD_TAG_Z_CLOUDFLARE
   ```

4. `sudo systemctl daemon-reload && sudo systemctl restart eos-ui`.

**Kontrolný zoznam pravidla Access** (Zero Trust → Access → Applications → EOS). Pravidlo pustí ľudí ku všetkým stránkam EOS, nielen k chatu:

- aplikácia pokrýva celú doménu EOS (cesta prázdna alebo `/*`), nie iba časť,
- jediné pravidlo je **Allow** so zoznamom konkrétnych e-mailov (`Emails`), nie `Everyone`, celá doména e-mailu ani `Bypass`,
- prihlásenie cez jednorazový kód alebo Google, dĺžka relácie najviac 24 hodín,
- žiadne servisné tokeny (`Service Auth`), kým ich nič nepotrebuje,
- tunel `cloudflared` smeruje iba na `http://127.0.0.1:8000` a v DNS nie je iný záznam na verejnú IP servera.

**Skúška:** v anonymnom okne prehliadača sa doména zastaví na prihlásení Cloudflare. Po prihlásení e-mailom mimo zoznamu Cloudflare prístup odmietne. Povolený e-mail EOS otvorí a chat sa zobrazí, ak je e-mail aj v `EOS_CHAT_USERS`.

`cloudflared` musí bežať na tom istom serveri a posielať požiadavky na `http://127.0.0.1:8000`. Spojenie
odinakiaľ (napr. z kontajnera) EOS odmietne. Pri prvej požiadavke EOS stiahne verejné kľúče z
`https://<tím>.cloudflareaccess.com/cdn-cgi/access/certs`, takže služba potrebuje odchádzajúce HTTPS.
Keď sa panel chatu cez doménu nezobrazí, `journalctl -u eos-ui -n 50 | grep "Cloudflare Access"` ukáže dôvod
(bez tokenu, e-mail iba skrátený):

| Správa | Riešenie |
| --- | --- |
| `hlavička Host je „…“, čaká sa „…“` | V tuneli (Zero Trust → Networks → Tunnels → Public Hostname) nechaj **HTTP Host Header** prázdne alebo daj doménu z `EOS_CF_ORIGIN`. |
| `spojenie z …, nie z loopbacku` | Služba tunela musí byť `http://127.0.0.1:8000` a cloudflared musí bežať na tomto serveri. |
| `požiadavka bez Cf-Access-Jwt-Assertion` | Doména nie je za aplikáciou Cloudflare Access alebo má pravidlo Bypass. |
| `token odmietnutý (InvalidAudienceError)` | `EOS_CF_ACCESS_AUD` nesedí s AUD tagom aplikácie. |
| `token odmietnutý (InvalidIssuerError)` alebo `(PyJWKClientError)` | `EOS_CF_ACCESS_TEAM` nesedí s `<tím>.cloudflareaccess.com`, alebo server nemá odchádzajúce HTTPS. |
| `x***@… nie je v EOS_CHAT_USERS` | Do zoznamu daj e-mail, ktorým sa prihlasuješ do Cloudflare Access. |
Ak služba počas odoslania spadne, v `intake/_eos/prevadzka/mail-attempts/` ostane
záznam pokusu. Pred opakovaním over v Gmaile, či prijal správu s daným Message-ID.

Ak bol proces násilne ukončený počas odpovede, ostane v priečinku používateľa chatu
zámok `.request`. EOS ho po 5 minútach považuje za opustený a pri ďalšej správe ho nahradí.
Ručne ho mazať netreba.

### Pracovný chat a osobný Gmail

Claude je vpravo v celom EOS. Na mobile otvára panel tlačidlo **Claude**.
Použi rovnaký Tailscale účet na mobile aj na počítači, aby mal EOS prístup k tým
istým uloženým rozhovorom. Návrh z panelu ide do **Stav → Pre Robina** až po
odoslaní formulára. Text rozhovoru sa na nástenku automaticky neprikladá.
Autor návrhu sa určí podľa `EOS_NASTENKA_AUTORI` (Tailscale login → `marco` alebo `robino`).
Účet, ktorý v zozname nie je, návrh neodošle a dostane chybu 403.

Na osobné schránky nastav `EOS_GMAIL_USERS` na povolené Tailscale účty. Každý si
potom v **Ponuky → Gmail** pripojí svoju schránku. Zdieľaná konfigurácia sa v tomto
režime nepoužíva. Pripojenia sa ukladajú vedľa nej do podpriečinka `accounts/`.
Pre režim iba s konceptmi nastav `EOS_MAIL_SENDERS=`. Existujúce ponuky z Gmailu
bez záznamu o zdrojovej schránke ostanú prístupné, ale ich pôvodné vlákno sa
v osobnom režime nepripojí automaticky. Nové importy si príslušnosť pamätajú.

Claude v EOS dokáže pripraviť aj návrh dodávateľa. Skús napríklad
„Pridaj dodávateľa Ukážkové náradie, kategória Nástroje, dodáva meradlá“.
V chate otvor **Skontrolovať dodávateľa** a vo formulári potvrď **Uložiť**.
Návrh je viditeľný iba v tvojom rozhovore. Uložený dodávateľ je v spoločnom zozname EOS.

V **Zákazky → Nová zákazka** môže inžinier načítať objednávky zo svojej
pripojenej schránky. Vyberie vlákno, skontroluje predvyplnené údaje a založí
zákazku. EOS preberá predmet a odosielateľa a vyplní ďalšie hodnoty, ak ich
správa uvádza na označených riadkoch. Potvrdené údaje aj pôvodný text uloží
do súboru v podkladoch zákazky. Prílohy z e-mailu ukáže podľa názvu, výkresy
sa nahrávajú ručne. Rovnaká schránka a vlákno smerujú na už založenú zákazku.
Načítanie prebieha na výslovný pokyn v rozhraní.
