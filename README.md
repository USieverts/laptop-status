# Laptop-status

Et lille værktøj udviklet til N. Zahles Skole der holder øje med, hvornår skolens bærbare Windows computere sidst har været tændt og på netværket, og hvornår de sidst er blevet tilset.

Hver bærbar kører PowerShell-scriptet checkin.ps1 ved opstart, som melder sig ind ("checker ind") hos en lille webserver skrevet i Python. Serveren gemmer tidspunkterne i en CSV-fil og viser en oversigt i browseren. Maskiner, der ikke har været brugt eller tilset længe, bliver markeret med først orange og derefter rød farve.

## Indhold

| Fil | Beskrivelse |
|---|---|
| `laptopstatus.py` | Webserveren med oversigtssiden og checkin-endpointet |
| `checkin.ps1` | Scriptet der køres på hver bærbar og melder den ind |
| `laptops.example.csv` | Eksempel på CSV-filen (den rigtige `laptops.csv` oprettes automatisk) |
| `favicon.ico` | favicon til oversigtssiden

## Krav

- **Server:** Python 3 (der bruges kun standardbiblioteket). Skal kunne svarer på echo requests.
- **Bærbare:** Windows med PowerShell.

## Opsætning

### 1. Serveren

Ret disse to værdier øverst i `laptopstatus.py`:

```python
KODEORD = "skift til eget kodeord"   # Kodeord til oversigtssiden (brugernavnet er: admin)
TOKEN   = "skift til eget token"     # Skal være det samme som i checkin.ps1
```

Du kan også justere:

- `PORT`: standard er `8080`
- `DAGE_KRITISK`: efter så mange dage uden checkin vises antallet med orange (standard 60)
- `DAGE_ALARM`: efter så mange dage uden checkin vises antallet med rødt (standard 90)

Start serveren:

```
python laptopstatus.py
```

Oversigten kan nu åbnes på `http://<server>:8080/` med brugernavnet `admin` og kodeordet der er sat i laptopstatus.py.

### 2. De bærbare

Ret disse to værdier øverst i `checkin.ps1`:

```powershell
$Server = "din-server.example.dk"   # Serverens adresse
$Token  = "skift til eget token"    # Skal være det samme som TOKEN i laptopstatus.py
```

Du kan også justere:

- `$NetTimeout`: hvor lang tid netværket prøves i før det opgives (standard 120 sekunder)
- `$NetRetryTime`: ventetid mellem test af netværkforbindelse (standard 5 sekunder)
- `$MaxTries`: hvor mange gange checkin skal prøves før det opgives (standard 5)
- `$TimeOut`: timeout for checkin forsøg (standard 10 sekunder)
- `$NextTryWaitTime`: ventetid mellem checkin forsøg (standard 30 sekunder)

Kør scriptet ved opstart eller login, f.eks. med Windows Opgavestyring, en GPO / Intune, eller via Run-nøgle i registreringsdatabasen.

Scriptet:

1. venter op til `$NetTimeout` på, at netværket og serveren kan nås
2. sender computernavn og token til `/checkin`
3. prøver igen op til `$MaxTries` gange med `$NextTryWaitTime` sekunders mellemrum, hvis det fejler

Er maskinen ikke på listen bliver den automatisk tilføjet.

## Brug af oversigtssiden

- **Kolonneoverskrifterne** sorterer tabellen.
- **Note:** skriv en note og tryk Enter for at gemme den.
- **Tilset:** registrerer, at maskinen er blevet tilset i dag.
- **Slet:** fjerner maskinen fra listen.

## Firewall

Følgende forbindelser skal være tilladt fra de computere, der afvikler scriptet, til serveren, der hoster webserveren:

| Port | Beskrivelse |
|---|---|
| `TCP port 8080` | Porten webserveren svarer på (skal matche PORT i laptopstatus.py) |
| `ICMP 8 (Echo Request)` | Bruges til at teste netværket |

## Sikkerhed

- Trafikken foregår via almindelig HTTP, hvilket betyder, at token og adgangskode sendes ukrypteret. Løsningen bør derfor udelukkende anvendes på interne netværk og først efter en konkret vurdering af de tilhørende sikkerhedsrisici.
