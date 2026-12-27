# Thin PowerShell wrapper around printlabel for the Brother PT-P300BT.
# Adds what Python cannot do on its own: WinRT Bluetooth pairing, PnP device
# reset, COM-port discovery by MAC, and colored console output. Everything
# else (font resolution, rendering, preview, status, copies) is delegated.

param(
    [Parameter(Position=0)]
    [string]$MyInput,              # Text to print (positional, optional: .\print-label.ps1 "text")
    [switch]$Pair,                 # Pair via Bluetooth instead of printing
    [string]$Font      = "calibri.ttf",  # Font file name or friendly name (e.g. "Arial Bold")
    [int]$FontScale    = 50,       # Font scale % passed to printlabel (default: 50)
    [switch]$Feed,                 # Eject tape after printing (default: no-feed/chaining mode)
    [int]$Copies       = 1,        # Number of copies to print
    [int]$X            = 0,        # Repeat text N times on one label (e.g. -X 3 → "text text text")
    [string]$QR,                   # Render text as QR code before the label text
    [string]$Barcode,              # Render text as Code 128 barcode before the label text
    [switch]$Preview,              # Render and show label image without printing
    [switch]$PreviewFonts,         # Render label in all common fonts and show combined image
    [switch]$Status,               # Query printer/cassette status without printing
    [ValidateSet(4, 6, 9, 12)]
    [int]$TapeWidth    = 0,        # Tape width in mm (needed for third-party cassettes)
    [ValidateSet("left", "center", "right")]
    [string]$Align     = "left",   # Align the lines of a multi-line text
    [switch]$ThirdPartyTape,       # Print despite "media not loaded" (clone tape without ID resistor)
    [switch]$Gui,                  # Launch the graphical interface and exit
    [switch]$Version               # Show script and printlabel versions and exit
)

$scriptVersion = "2.0.0"
$printDir      = if ($PSScriptRoot) { $PSScriptRoot } else { "$HOME\PT-P300BT" }
$deviceName    = "PT-P300BT"
$logFile       = "$printDir\print.log"

# The Python that has the printlabel package: an explicit choice, the venv from
# setup.cmd, a development venv, or whatever is on PATH.
function Find-Python {
    if ($env:PRINTLABEL_PYTHON) { return $env:PRINTLABEL_PYTHON }
    foreach ($candidate in @("venv\Scripts\python.exe", ".venv\Scripts\python.exe")) {
        $path = Join-Path $printDir $candidate
        if (Test-Path $path) { return $path }
    }
    $onPath = Get-Command python -ErrorAction SilentlyContinue
    if ($onPath) { return $onPath.Source }
    return $null
}
$python = Find-Python
# In a source checkout the package runs from src without being installed.
$srcDir = Join-Path $printDir "src"
if (Test-Path $srcDir) { $env:PYTHONPATH = $srcDir }

# -X repeats the label N times on one label
# Single-line: repeats text  → "MYTEXT MYTEXT MYTEXT"
# Multiline:   tiles rendered block side-by-side via --repeat (pixel-perfect column alignment)
$repeatArg = 1
if ($X -gt 1) {
    if ([string]::IsNullOrWhiteSpace($MyInput)) {
        # Repeating nothing produced a run of spaces, which is truthy and so
        # slipped past the usage guard and printed a blank label.
        Write-Host "  [ERROR] -X needs label text. Example: .\print-label.ps1 'text' -X 3" -ForegroundColor Red
        exit 1
    }
    if ($MyInput -match '\\n') {
        $repeatArg = $X   # multiline: tiled at render level in printlabel
    } else {
        $MyInput = (1..$X | ForEach-Object { $MyInput }) -join " "
    }
}

# ── GUI ───────────────────────────────────────────────────────────────────────
if ($Gui) {
    if (-not $python) {
        Write-Host "  [ERROR] Python not found. Install Python and ensure it is on PATH." -ForegroundColor Red
        exit 1
    }
    $pythonw = Join-Path (Split-Path $python) "pythonw.exe"
    $launcher = if (Test-Path $pythonw) { $pythonw } else { $python }
    Start-Process $launcher -ArgumentList "-m printlabel.gui" -WorkingDirectory $printDir
    Write-Host "Launched label printer GUI." -ForegroundColor Cyan
    exit 0
}

# ── Version ───────────────────────────────────────────────────────────────────
if ($Version) {
    Write-Host "print-label.ps1  v$scriptVersion" -ForegroundColor Cyan
    if ($python) {
        & $python -m printlabel --version 2>$null | ForEach-Object { Write-Host $_ -ForegroundColor Cyan }
    }
    exit 0
}

# ── Usage ─────────────────────────────────────────────────────────────────────
if (-not $Pair -and -not $MyInput -and -not $Status -and -not $Feed -and -not $QR -and -not $Barcode -and -not $PreviewFonts -and -not $Gui) {
    Write-Host "print-label.ps1  v$scriptVersion" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Usage:" -ForegroundColor Cyan
    Write-Host "  .\print-label.ps1 [text]                                  # print a label"
    Write-Host "  .\print-label.ps1 [text] -Feed                            # print and eject tape"
    Write-Host "  .\print-label.ps1 -Feed                                   # eject tape only (no text)"
    Write-Host "  .\print-label.ps1 [text] -Copies 3                        # print 3 copies"
    Write-Host "  .\print-label.ps1 [text] -X 3                             # repeat text 3x on one label"
    Write-Host "  .\print-label.ps1 [text] -QR 'https://…'                  # add a QR code before the text"
    Write-Host "  .\print-label.ps1 [text] -Barcode 'AB-1234'               # add a Code 128 barcode before the text"
    Write-Host "  .\print-label.ps1 [text] -Font arial.ttf                  # choose font (friendly names OK)"
    Write-Host "  .\print-label.ps1 [text] -FontScale 80                    # larger text (default: 50)"
    Write-Host "  .\print-label.ps1 [text] -Align center                    # align the lines: left, center, right"
    Write-Host "  .\print-label.ps1 [text] -Preview                         # preview only, no print"
    Write-Host "  .\print-label.ps1 [text] -PreviewFonts                    # compare all fonts"
    Write-Host "  .\print-label.ps1 -Status                                 # query cassette/printer status"
    Write-Host "  .\print-label.ps1 [text] -TapeWidth 12 -ThirdPartyTape    # tape the printer cannot identify"
    Write-Host "  .\print-label.ps1 -Gui                                    # launch the graphical interface"
    Write-Host "  .\print-label.ps1 -Pair                                   # pair via Bluetooth"
    Write-Host "  .\print-label.ps1 -Version                                # show version"
    exit 1
}

# ── Logging helper ─────────────────────────────────────────────────────────────
function Write-Log($message) {
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    try { "$ts  $message" | Add-Content -Path $logFile -Encoding UTF8 -ErrorAction Stop } catch {}
}

# ── Helper: pairing instructions ───────────────────────────────────────────────
function Show-PairingHelp {
    Write-Host ""
    Write-Host "HOW TO PAIR $deviceName" -ForegroundColor Yellow
    Write-Host "─────────────────────────────────────────────────────" -ForegroundColor Yellow
    Write-Host "  1. Turn on the printer (hold the power button)."
    Write-Host "  2. Press and hold the Bluetooth button on the printer"
    Write-Host "     until the Bluetooth LED starts blinking (pairing mode)."
    Write-Host "  3. Open Windows Settings > Bluetooth & devices > Add device."
    Write-Host "  4. Choose 'Bluetooth', wait for '$deviceName' to appear, click it."
    Write-Host "  5. Windows will install the Bluetooth Serial Port (COM port)."
    Write-Host "  6. Run this script again once pairing is complete."
    Write-Host "─────────────────────────────────────────────────────" -ForegroundColor Yellow
    Write-Host ""
}

# ── Helper: re-pair instructions ───────────────────────────────────────────────
function Show-RepairHelp($device) {
    Write-Host ""
    Write-Host "TO RE-PAIR THE DEVICE:" -ForegroundColor Yellow
    Write-Host "─────────────────────────────────────────────────────" -ForegroundColor Yellow
    Write-Host "  Option A – via Settings (recommended):"
    Write-Host "    1. Open Settings > Bluetooth & devices."
    Write-Host "    2. Find '$($device.FriendlyName)', click the three dots > Remove device."
    Write-Host "    3. Then follow the pairing steps above."
    Write-Host ""
    Write-Host "  Option B – via Command Prompt or PowerShell (run as Administrator):"
    Write-Host "    pnputil /remove-device '$($device.InstanceId)'"
    Write-Host "    Then follow the pairing steps above."
    Write-Host "─────────────────────────────────────────────────────" -ForegroundColor Yellow
    Write-Host ""
}

# ── Helper: pair via WinRT Bluetooth API ───────────────────────────────────────
function Invoke-BluetoothPair {
    # WinRT type loading requires Windows PowerShell 5.1 – re-launch automatically in PS 7+
    if ($PSVersionTable.PSVersion.Major -ge 7) {
        Write-Host "  PS 7 detected – re-launching pair via Windows PowerShell 5.1..." -ForegroundColor Cyan
        powershell.exe -NoProfile -File "$PSScriptRoot\print-label.ps1" -Pair
        return ($LASTEXITCODE -eq 0)
    }

    # Load WinRT types (PS 5.1 syntax, hidden from PS7 parser via Invoke-Expression)
    try {
        Invoke-Expression '$null = [Windows.Devices.Bluetooth.BluetoothDevice, Windows.Devices.Bluetooth, ContentType = WindowsRuntime]'
        Invoke-Expression '$null = [Windows.Devices.Enumeration.DeviceInformation, Windows.Devices.Enumeration, ContentType = WindowsRuntime]'
        Invoke-Expression '$null = [Windows.Devices.Enumeration.DevicePairingKinds, Windows.Devices.Enumeration, ContentType = WindowsRuntime]'
        Add-Type -AssemblyName System.Runtime.WindowsRuntime -ErrorAction Stop
    } catch {
        Write-Host "  [ERROR] Could not load WinRT types: $_" -ForegroundColor Red
        Write-Host "  Try pairing via Settings > Bluetooth & devices instead." -ForegroundColor Yellow
        return $false
    }

    # Await helper for WinRT IAsyncOperation<T>
    $asTaskGeneric = ([System.WindowsRuntime.AsyncInfo].GetMethods() |
        Where-Object { $_.Name -eq 'Run' -and $_.GetParameters().Count -eq 1 })[0]
    function WaitFor($winRtTask, $type) {
        $task = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($winRtTask))
        $task.Wait(-1) | Out-Null
        return $task.Result
    }

    Write-Host "`n========== BLUETOOTH PAIRING =========" -ForegroundColor Cyan
    Write-Host "  Make sure the printer is ON and in pairing mode"
    Write-Host "  (hold the BT button until the LED blinks)."
    Write-Host ""

    $selector = [Windows.Devices.Bluetooth.BluetoothDevice]::GetDeviceSelectorFromPairingState($false)
    Write-Host "  Scanning for unpaired devices..." -ForegroundColor Cyan
    $found = WaitFor ([Windows.Devices.Enumeration.DeviceInformation]::FindAllAsync($selector)) `
                     ([Windows.Devices.Enumeration.DeviceInformationCollection])

    $target = $found | Where-Object { $_.Name -like "*$deviceName*" } | Select-Object -First 1

    if (-not $target) {
        Write-Host "  [NOT FOUND] No unpaired $deviceName found nearby." -ForegroundColor Red
        Write-Host "  Check that the printer is on and in pairing mode." -ForegroundColor Yellow
        return $false
    }

    Write-Host "  [FOUND]  $($target.Name) – pairing..." -ForegroundColor Green

    $btDevice = WaitFor ([Windows.Devices.Bluetooth.BluetoothDevice]::FromIdAsync($target.Id)) `
                        ([Windows.Devices.Bluetooth.BluetoothDevice])

    $pairResult = WaitFor ($btDevice.DeviceInformation.Pairing.PairAsync(
                      [Windows.Devices.Enumeration.DevicePairingKinds]::ConfirmOnly)) `
                          ([Windows.Devices.Enumeration.DevicePairingResult])

    if ($pairResult.Status -in 'Paired', 'AlreadyPaired') {
        Write-Host "  [SUCCESS] Status: $($pairResult.Status)" -ForegroundColor Green
        Write-Host "  Waiting for Windows to install the COM port..." -ForegroundColor Cyan
        Start-Sleep -Seconds 6
        return $true
    } else {
        Write-Host "  [FAILED]  Status: $($pairResult.Status)" -ForegroundColor Red
        return $false
    }
}

# ── Helper: run printlabel in $printDir ─────────────────────────────────────
function Invoke-PrintLabelPy([string[]]$ArgumentList) {
    Push-Location $printDir
    try {
        return & $python -m printlabel @ArgumentList 2>&1
    } finally {
        Pop-Location
    }
}

# ── If -Pair flag given, pair and exit ─────────────────────────────────────────
if ($Pair) {
    $ok = Invoke-BluetoothPair
    if ($ok) {
        Write-Host "`n  Run '.\print-label.ps1 <text>' to print a label.`n" -ForegroundColor Green
    } else {
        Show-PairingHelp
    }
    if ($ok) { exit 0 } else { exit 1 }
}

# ── Preflight: Python + printlabel ──────────────────────────────────────────
Write-Host "`n========== PREFLIGHT CHECK ===========" -ForegroundColor Cyan

if (-not $python) {
    Write-Host "  [ERROR] Python not found. Install Python and ensure it is on PATH." -ForegroundColor Red
    exit 1
}
$pyVersion = & $python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "  [ERROR] Python at $python does not run." -ForegroundColor Red
    exit 1
}
Write-Host "  [OK] $pyVersion" -ForegroundColor Green

& $python -c "import printlabel" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  [ERROR] The printlabel package is not installed for $python. Run setup.cmd." -ForegroundColor Red
    exit 1
}
Write-Host "  [OK] printlabel package found" -ForegroundColor Green

# ── Preview modes (no printer needed) ──────────────────────────────────────────
if ($Preview -or $PreviewFonts) {
    Write-Host "`n========== PREVIEW ===================" -ForegroundColor Cyan
    Write-Host "  Rendering: $MyInput  (Font: $Font  FontScale: $FontScale%)" -ForegroundColor Cyan
    $previewArgs = [System.Collections.Generic.List[string]]::new()
    if ($PreviewFonts) {
        $previewArgs.AddRange([string[]]@('--preview-fonts'))
    } else {
        $previewArgs.AddRange([string[]]@('--preview', '--font', $Font))
    }
    $previewArgs.AddRange([string[]]@('--font-scale', "$FontScale"))
    if ($TapeWidth -gt 0) { $previewArgs.AddRange([string[]]@('--tape-width', "$TapeWidth")) }
    if ($Align -ne "left") { $previewArgs.AddRange([string[]]@('--align', $Align)) }
    if ($repeatArg -gt 1) { $previewArgs.AddRange([string[]]@('--repeat', "$repeatArg")) }
    if ($QR)              { $previewArgs.AddRange([string[]]@('--qr', $QR)) }
    if ($Barcode)         { $previewArgs.AddRange([string[]]@('--barcode', $Barcode)) }
    if ($MyInput)         { $previewArgs.Add($MyInput) }
    Invoke-PrintLabelPy $previewArgs | ForEach-Object { Write-Host "  $_" }
    Write-Host "======================================`n" -ForegroundColor Cyan
    exit 0
}

# ── Step 1: Check Bluetooth pairing ───────────────────────────────────────────
Write-Host "`n========== BLUETOOTH STATUS ==========" -ForegroundColor Cyan
$device = Get-PnpDevice -Class Bluetooth |
    Where-Object { $_.FriendlyName -like "*$deviceName*" } |
    Select-Object -First 1

if (-not $device) {
    Write-Host "  [NOT FOUND] $deviceName is NOT paired with this PC." -ForegroundColor Red
    Write-Host ""
    Write-Host "  Currently paired Bluetooth devices:" -ForegroundColor DarkGray
    Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue |
        Where-Object { $_.Status -eq "OK" -and $_.FriendlyName -notmatch "^(Microsoft|Bluetooth|Generic|Energiearmes|Generisches|Dienst|Geräte)" } |
        Select-Object -First 8 |
        ForEach-Object { Write-Host "    • $($_.FriendlyName)" -ForegroundColor DarkGray }
    Write-Host ""
    Write-Host "  Is the printer turned on and in range?" -ForegroundColor Yellow
    Write-Host "  To pair: run '.\print-label.ps1 -Pair'  or  Settings > Bluetooth & devices." -ForegroundColor Yellow
    Show-PairingHelp
    Write-Log "ERROR | Device not found"
    exit 1
}

Write-Host "  [PAIRED]  $($device.FriendlyName)" -ForegroundColor Green
Write-Host "  Status  : $($device.Status)"
Write-Host "  Instance: $($device.InstanceId)"

if ($device.Status -ne "OK") {
    Write-Host ""
    Write-Host "  [WARNING] Device status is '$($device.Status)' – not 'OK'." -ForegroundColor Yellow
    Write-Host "  The printer may be off, out of range, or need re-pairing." -ForegroundColor Yellow
    Show-RepairHelp $device
    # Continue anyway – the reset cycle below may recover it.
}

# ── Step 2: Detect COM port ────────────────────────────────────────────────────
Write-Host "`n========== COM PORT DETECTION ========" -ForegroundColor Cyan

# Extract MAC from InstanceId: BTHENUM\DEV_EC7949655451\... → EC7949655451
$mac = $null
if ($device.InstanceId -match 'DEV_([0-9A-Fa-f]{12})') {
    $mac = $Matches[1].ToUpper()
}

# Match COM port by MAC (works even when friendly name is the generic German string)
$comDevice = $null
if ($mac) {
    # Bluetooth SPP usually exposes two Ports entries (incoming + outgoing);
    # keep one, otherwise -match filters the array instead of setting $Matches.
    $comDevice = Get-PnpDevice -Class Ports -ErrorAction SilentlyContinue |
        Where-Object { $_.InstanceId -like "*$mac*" -and $_.FriendlyName -match "COM\d+" } |
        Select-Object -First 1
}
if (-not $comDevice) {
    $comDevice = Get-PnpDevice -Class Ports -ErrorAction SilentlyContinue |
        Where-Object { $_.FriendlyName -like "*$deviceName*" -and $_.FriendlyName -match "COM\d+" } |
        Select-Object -First 1
}

$port = $null
if ($comDevice -and $comDevice.FriendlyName -match "COM(\d+)") {
    $port = "COM$($Matches[1])"
}

if ($port) {
    Write-Host "  [FOUND]   COM port: $port" -ForegroundColor Green
    Write-Host "  Device  : $($comDevice.FriendlyName)"
} else {
    Write-Host "  [NOT FOUND] No COM port detected for $deviceName." -ForegroundColor Red
    if ($mac) { Write-Host "  Searched by MAC: $mac" -ForegroundColor DarkGray }
    Write-Host ""
    Write-Host "  Active Bluetooth COM ports on this PC:" -ForegroundColor DarkGray
    Get-PnpDevice -Class Ports -ErrorAction SilentlyContinue |
        Where-Object { $_.InstanceId -like "BTHENUM*" -and $_.Status -eq "OK" } |
        ForEach-Object { Write-Host "    • $($_.FriendlyName)  [$($_.InstanceId)]" -ForegroundColor DarkGray }
    Write-Host ""
    Write-Host "  Fix options:" -ForegroundColor Yellow
    Write-Host "    1. Open Control Panel > Bluetooth > COM Ports tab > Add (Outgoing)."
    Write-Host "    2. In Device Manager, find the device under Ports with a warning icon,"
    Write-Host "       right-click > Update driver > Let me pick > 'Standard Serial over Bluetooth link'."
    Write-Host "    3. Remove and re-pair the device (see below)."
    Show-RepairHelp $device
    Write-Log "ERROR | COM port not found (MAC: $mac)"
    exit 1
}

Write-Host "======================================`n" -ForegroundColor Cyan

# ── Status mode: query cassette/printer info and exit ─────────────────────────
if ($Status) {
    Write-Host "========== PRINTER STATUS ============" -ForegroundColor Cyan
    $statusOutput = Invoke-PrintLabelPy @('--status', '--comport', $port)
    $inTraceback = $false
    foreach ($line in $statusOutput) {
        if ($line -match "^Traceback") { $inTraceback = $true }
        if ($inTraceback -or $line -match "SerialException|Exception:|error:|Cannot open|^\s+File ") {
            Write-Host "  $line" -ForegroundColor Red
        } elseif ($line -match "^Errors:" -and $line -notmatch "None$") {
            Write-Host "  $line" -ForegroundColor Red
        } elseif ($line -match "^Tape width:") {
            # Highlight tape width value in green
            $parts = $line -split ":", 2
            Write-Host -NoNewline "  $($parts[0]):"
            Write-Host " $($parts[1].TrimStart())" -ForegroundColor Green
        } else {
            Write-Host "  $line"
        }
        if ($inTraceback -and $line -match "SerialException|Exception:") { $inTraceback = $false }
    }
    Write-Host "======================================`n" -ForegroundColor Cyan
    exit 0
}

# ── Feed-only mode (no text) ──────────────────────────────────────────────────
if ($Feed -and -not $MyInput -and -not $QR -and -not $Barcode) {
    Write-Host "`n========== FEED ONLY =================" -ForegroundColor Cyan
    Write-Host "  Ejecting tape on $port..." -ForegroundColor Cyan
    $feedArgs = [System.Collections.Generic.List[string]]::new()
    $feedArgs.AddRange([string[]]@('--feed', '--comport', $port))
    if ($TapeWidth -gt 0) { $feedArgs.AddRange([string[]]@('--tape-width', "$TapeWidth")) }
    if ($ThirdPartyTape)  { $feedArgs.Add('--ignore-media-error') }
    $feedOutput = Invoke-PrintLabelPy $feedArgs
    $feedOutput | ForEach-Object { Write-Host "  $_" }
    if (($feedOutput | Out-String) -match "All done") {
        Write-Host "  Tape fed successfully." -ForegroundColor Green
        $feedOk = $true
    } else {
        Write-Host "  [WARN] Feed may not have completed — check printer." -ForegroundColor Yellow
        $feedOk = $false
    }
    Write-Host "======================================`n" -ForegroundColor Cyan
    Write-Log "FEED | Port=$port"
    if ($feedOk) { exit 0 } else { exit 1 }
}

# ── Step 3: BT device reset (admin only) ──────────────────────────────────────
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)

if ($isAdmin) {
    try {
        Disable-PnpDevice -InstanceId $device.InstanceId -Confirm:$false -ErrorAction Stop
        Start-Sleep -Seconds 2
        Enable-PnpDevice  -InstanceId $device.InstanceId -Confirm:$false -ErrorAction Stop
        Start-Sleep -Seconds 2
        Write-Host "  [OK] BT device reset complete." -ForegroundColor DarkGray
    } catch {
        Write-Host "  [WARN] BT device reset failed: $_" -ForegroundColor Yellow
    }
} else {
    Write-Host "  [INFO] BT device reset skipped (not running as Administrator)." -ForegroundColor DarkGray
    Write-Host "  [TIP]  For a more reliable first connection, run as admin:" -ForegroundColor DarkGray
    # Escape single quotes and use whichever PowerShell is actually installed,
    # so the suggested command can be pasted verbatim.
    $tipShell = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $tipInput = $MyInput -replace "'", "''"
    $tipPath = $PSCommandPath -replace "'", "''"
    Write-Host "         Start-Process $tipShell -Verb RunAs -ArgumentList `"-File '$tipPath' -MyInput '$tipInput'`"" -ForegroundColor DarkGray
}

# ── Step 4: Print ──────────────────────────────────────────────────────────────
# Font resolution (friendly names like "Arial Bold") is handled by printlabel.
$printArgs = [System.Collections.Generic.List[string]]::new()
$printArgs.AddRange([string[]]@('--comport', $port, '--font', $Font, '--font-scale', "$FontScale"))
# Pass the feed choice explicitly — omitting --no-feed alone lets a config
# file with "no_feed": true silently override -Feed.
if ($Feed)            { $printArgs.Add('--feed') } else { $printArgs.Add('--no-feed') }
if ($Copies -gt 1)    { $printArgs.AddRange([string[]]@('--copies', "$Copies")) }
if ($repeatArg -gt 1) { $printArgs.AddRange([string[]]@('--repeat', "$repeatArg")) }
if ($QR)              { $printArgs.AddRange([string[]]@('--qr', $QR)) }
if ($Barcode)         { $printArgs.AddRange([string[]]@('--barcode', $Barcode)) }
# Third-party cassettes have no ID resistor, so the printer reports "media not
# loaded" and no width; the declared width is then the only usable information.
if ($TapeWidth -gt 0)  { $printArgs.AddRange([string[]]@('--tape-width', "$TapeWidth")) }
if ($ThirdPartyTape)   { $printArgs.Add('--ignore-media-error') }
if ($Align -ne "left") { $printArgs.AddRange([string[]]@('--align', $Align)) }
if ($MyInput)         { $printArgs.Add($MyInput) }

$result       = Invoke-PrintLabelPy $printArgs
$errorMessage = $result | Out-String

# ── Step 5: Output & status parsing ───────────────────────────────────────────
Write-Host "`n========== PRINT OUTPUT ==========" -ForegroundColor Green
$result | ForEach-Object { Write-Host $_ }
Write-Host "==================================`n" -ForegroundColor Green

# Surface printer errors reported in the status response
$printerErrors = @($result | Where-Object { $_ -match "^Errors:" -and $_ -notmatch "None$" })
if ($printerErrors.Count -gt 0) {
    Write-Host "  [PRINTER ERROR] $($printerErrors -join ', ')" -ForegroundColor Red
}

# Show tape info extracted from the status response
$tapeWidth = ($result | Where-Object { $_ -match "^Tape width:" } | Select-Object -First 1) -replace "Tape width: ", ""
$tapeType  = ($result | Where-Object { $_ -match "^Tape type:"  } | Select-Object -First 1) -replace "Tape type: ", ""
if ($tapeWidth) {
    Write-Host "  Tape    : $tapeWidth  ($tapeType)" -ForegroundColor DarkGray
}

$success = $errorMessage -match "All done"
if ($success) {
    Write-Host "SUCCESS PRINTING`n" -ForegroundColor Green
    Write-Log "OK   | Input='$MyInput' | Port=$port | FontScale=$FontScale% | Copies=$Copies | Feed=$($Feed.IsPresent) | Tape=$tapeWidth"
} else {
    Write-Host "  [FAILED] Printing did not complete successfully." -ForegroundColor Red
    Write-Log "FAIL | Input='$MyInput' | Port=$port | $($errorMessage.Trim())"
}

# ── Debug information ──────────────────────────────────────────────────────────
Write-Host "DEBUG INFO:" -ForegroundColor Cyan
Write-Host "  Input    : $MyInput"
Write-Host "  Port     : $port"
Write-Host "  FontScale: $FontScale%"
Write-Host "  Copies   : $Copies"
Write-Host "  Feed     : $($Feed.IsPresent)"
Write-Host "  Device   : $($device.FriendlyName) [$($device.Status)]"
Write-Host "  Instance : $($device.InstanceId)"
Write-Host "  Print Dir: $printDir"
Write-Host "  Log File : $logFile"
Write-Host "  Admin    : $isAdmin"

if (-not $success) { exit 1 }
exit 0
