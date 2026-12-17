#################################################
# Gennemfører et checkin på laptop-status siden #
#################################################

$Server = "laptop-status.zahles.dk"			# Server URL
$NetTimeout = 120							# Tid i sekunder vi max. bruger på at teste netværket før det opgives
$NetRetryTime = 5							# Ventetid i sekunder mellem hvert test af netværket
$Elapsed = 0								# Tæller til den tid vi har testet i

$CheckinUrl = "http://" + $Server + ":8080/checkin"
$Token  = "TokenErMinBedsteVen"             # Token skal matche det som er sat på serveren
$MaxTries = 5                               # Antal forsøg på at melde maskinen til serveren
$Timeout = 10                               # Timeout i sekunder for hver request
$NextTryWaitTime = 30						# Ventetid i sekunder mellem hvert forsøg på checkin


# Prøv netværket hvert $NetRetryTime sekund indtil $NetTimeout er nået
while (-not (Test-Connection -ComputerName $Server -Count 1 -Quiet)) {

    if ($Elapsed -ge $NetTimeout) {
		# Abort abort, netværket er ikke klar
        exit 1 
    }

    Start-Sleep -Seconds $NetRetryTime
    $Elapsed += $NetRetryTime
}
# Netværket er klar! Let's ago!


#Prøv checkin $MaxTries gange med $NextTryWaitTime sekunders mellemrum
for ($i = 0; $i -lt $MaxTries; $i++) {
    try {
        Invoke-RestMethod -Uri $CheckinUrl -Method Post -Body @{ navn = $env:COMPUTERNAME; token = $Token } -TimeoutSec $Timeout -UseBasicParsing | Out-Null
        break
    } catch {
        Start-Sleep -Seconds $NextTryWaitTime
    }
}