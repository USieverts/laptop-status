#################################################
# Gennemfører et checkin på laptop-status siden #
#################################################
# Køres via Run-nøglen i registreringsdatabasen:
# HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Run 
# Ny tekskstreng: powershell.exe -ExecutionPolicy Bypass -WindowStyle Hidden -File "Drev:\sti\til\checkin.ps1"


$Server = "laptop-status.zahles.dk"			# Server URL
$NetTimeout = 120							# Tid i sekunder der max. bruges på at teste netværket før det opgives
$NetRetryTime = 5							# Ventetid i sekunder mellem hvert test af netværket
$Elapsed = 0								# Tæller til den tid der er testet i

$CheckinUrl = "http://" + $Server + ":8080/checkin"
$Token  = "TokenErMinBedsteVen"             # Token som skal matche det som er sat på serveren
$MaxTries = 5                               # Antal gange der prøves at gennemføre checkin før det opgives
$Timeout = 10                               # Timeout i sekunder for hvert checkin forsøg
$NextTryWaitTime = 30						# Ventetid i sekunder mellem hvert checkin forsøg


# Prøv netværket hvert $NetRetryTime sekund indtil $NetTimeout er nået
while (-not (Test-Connection -ComputerName $Server -Count 1 -Quiet)) {

    if ($Elapsed -ge $NetTimeout) {
		# Netværket blev aldrig klart.. Abort abort!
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