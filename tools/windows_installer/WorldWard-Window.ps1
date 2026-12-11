# Opens WorldLoom in its own window instead of a browser tab. Installed beside
# Start-WorldWard.cmd and run, with no console, by WorldWard.exe.
#
# It changes nothing about how the game runs: the usual launcher
# (WorldWard\Start-WorldWard.ps1) starts the usual private host on 127.0.0.1, hidden and
# without opening a browser. This script shows a start-up screen while the host gets
# ready, then shows the game in a plain application window (Microsoft Edge, or Chrome,
# in "app" mode with its own profile). Closing that window stops the host this script
# started, and nothing else.
param(
    [ValidateRange(1, 65535)][int]$Port = 8765,
    [ValidateRange(10, 300)][int]$StartupLimitSeconds = 90
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

$root = $PSScriptRoot
$url = "http://127.0.0.1:$Port"
$launcher = Join-Path $root 'WorldWard\Start-WorldWard.ps1'
$iconPath = Join-Path $root 'WorldWard.ico'
# The window keeps its own browser profile (size, position, page settings) here.
$profileFolder = Join-Path $env:LOCALAPPDATA 'WorldWard\window'

function Show-WorldWardError([string]$Message) {
    [void][System.Windows.Forms.MessageBox]::Show($Message, 'WorldLoom',
        [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Warning)
}

function Test-WorldWardHost {
    $response = $null
    $reader = $null
    try {
        $request = [System.Net.HttpWebRequest]::Create("$url/api/catalog")
        $request.Proxy = $null
        $request.Timeout = 1200
        $request.ReadWriteTimeout = 1200
        $response = $request.GetResponse()
        $reader = New-Object System.IO.StreamReader($response.GetResponseStream())
        return (($reader.ReadToEnd() | ConvertFrom-Json).core.id -eq 'IRGS-CORE-3.3')
    } catch {
        return $false
    } finally {
        if ($null -ne $reader) { $reader.Dispose() }
        if ($null -ne $response) { $response.Dispose() }
    }
}

function Find-WindowBrowser {
    $found = @()
    foreach ($name in 'msedge.exe', 'chrome.exe') {
        foreach ($hive in 'HKCU:', 'HKLM:') {
            $key = "$hive\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\$name"
            try { $found += [string](Get-Item -LiteralPath $key -ErrorAction Stop).GetValue('') } catch { }
        }
    }
    foreach ($base in ${env:ProgramFiles(x86)}, $env:ProgramFiles, $env:LOCALAPPDATA) {
        if ($base) {
            $found += (Join-Path $base 'Microsoft\Edge\Application\msedge.exe')
            $found += (Join-Path $base 'Google\Chrome\Application\chrome.exe')
        }
    }
    foreach ($path in $found) {
        if ($path -and (Test-Path -LiteralPath $path -PathType Leaf)) { return $path }
    }
    return $null
}

function Start-GameWindow([string]$Browser) {
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $Browser
    # The window's own profile stays signed out: Edge would otherwise sign it in to the
    # Windows Microsoft account by itself and start syncing browsing data.
    $info.Arguments = ('--app={0} --user-data-dir="{1}" --no-first-run --no-default-browser-check ' +
        '--disable-background-mode --disable-sync --disable-features=msImplicitSignin ' +
        '--window-size=1440,900') -f $url, $profileFolder
    $info.UseShellExecute = $false
    return [System.Diagnostics.Process]::Start($info)
}

function Test-GameWindowOpen([string]$Browser) {
    # The window is open while any browser process still uses the WorldLoom profile.
    $name = Split-Path $Browser -Leaf
    $processes = Get-CimInstance Win32_Process -Filter "Name = '$name'" -ErrorAction SilentlyContinue
    foreach ($process in $processes) {
        if ($process.CommandLine -and $process.CommandLine.Contains($profileFolder)) { return $true }
    }
    return $false
}

function Stop-StartedHost($Process) {
    # Ends the hidden launcher this script started, and the host it started in turn.
    if ($null -eq $Process) { return }
    try { if ($Process.HasExited) { return } } catch { return }
    & (Join-Path $env:SystemRoot 'System32\taskkill.exe') /PID $Process.Id /T /F 2>&1 | Out-Null
}

function Show-StartupScreen($HostLauncher) {
    # Returns 'ready', 'stopped' (the launcher gave up) or 'slow' (limit reached).
    $form = New-Object System.Windows.Forms.Form
    $form.Text = 'WorldLoom'
    $form.FormBorderStyle = [System.Windows.Forms.FormBorderStyle]::None
    $form.StartPosition = [System.Windows.Forms.FormStartPosition]::CenterScreen
    $form.ClientSize = New-Object System.Drawing.Size(460, 190)
    $form.BackColor = [System.Drawing.Color]::FromArgb(37, 51, 56)
    $form.TopMost = $true
    if (Test-Path -LiteralPath $iconPath) { $form.Icon = New-Object System.Drawing.Icon($iconPath) }
    $title = New-Object System.Windows.Forms.Label
    $title.Text = 'WorldLoom'
    $title.Font = New-Object System.Drawing.Font('Georgia', 26)
    $title.ForeColor = [System.Drawing.Color]::FromArgb(231, 201, 139)
    $title.SetBounds(30, 26, 400, 50)
    $note = New-Object System.Windows.Forms.Label
    $note.Text = 'Waking the world. This can take up to half a minute.'
    $note.Font = New-Object System.Drawing.Font('Segoe UI', 10)
    $note.ForeColor = [System.Drawing.Color]::FromArgb(212, 195, 160)
    $note.SetBounds(32, 88, 400, 24)
    $bar = New-Object System.Windows.Forms.ProgressBar
    $bar.Style = [System.Windows.Forms.ProgressBarStyle]::Marquee
    $bar.MarqueeAnimationSpeed = 30
    $bar.SetBounds(32, 132, 396, 12)
    $form.Controls.AddRange(@($title, $note, $bar))
    $state = @{ Result = 'slow'; Started = [DateTime]::UtcNow; Shown = $false }
    $timer = New-Object System.Windows.Forms.Timer
    $timer.Interval = 400
    $timer.Add_Tick({
        if (-not $state.Shown) {
            # A program started without a window can have its first window kept hidden.
            # Showing it a second time makes sure the start-up screen is visible.
            $state.Shown = $true
            $form.Visible = $false
            $form.Visible = $true
            $form.Activate()
        }
        if (Test-WorldWardHost) { $state.Result = 'ready'; $form.Close(); return }
        if ($HostLauncher.HasExited) { $state.Result = 'stopped'; $form.Close(); return }
        if (([DateTime]::UtcNow - $state.Started).TotalSeconds -ge $StartupLimitSeconds) { $form.Close() }
    })
    $timer.Start()
    [void]$form.ShowDialog()
    $timer.Stop()
    $timer.Dispose()
    $form.Dispose()
    return $state.Result
}

$mutex = New-Object System.Threading.Mutex($false, "Local\WorldWard-Window-$Port")
$held = $false
$hostLauncher = $null
try {
    try { $held = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $held = $true }
    $browser = Find-WindowBrowser
    if (-not $held) {
        # WorldLoom is already open from here: show its window again and leave it running.
        if ($browser -and (Test-WorldWardHost)) { [void](Start-GameWindow $browser) }
        exit 0
    }
    if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
        Show-WorldWardError "WorldLoom is not complete in this folder:`n$root`n`nInstall it again."
        exit 1
    }
    [void][System.IO.Directory]::CreateDirectory($profileFolder)
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = Join-Path $PSHOME 'powershell.exe'
    # The usual launcher waits 25 seconds for the host; 60 is the most it accepts.
    $info.Arguments = ('-NoProfile -ExecutionPolicy Bypass -File "{0}" -Port {1} -NoBrowser ' +
        '-StartupWaitSeconds 60') -f $launcher, $Port
    $info.WorkingDirectory = $root
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $hostLauncher = [System.Diagnostics.Process]::Start($info)

    $result = Show-StartupScreen $hostLauncher
    if ($result -ne 'ready') {
        Stop-StartedHost $hostLauncher
        $logs = Join-Path $root 'FulcrumEngine\live'
        Show-WorldWardError ("WorldLoom could not start.`n`nIf another WorldLoom window is open, close it and " +
            "try again. Starting 'WorldLoom (in browser)' from the Start menu shows the reason in full.`n`n" +
            "Start-up notes are kept in:`n$logs")
        exit 1
    }
    if (-not $browser) {
        # No Edge or Chrome: fall back to the default browser. The host stops by itself
        # about two minutes after the last WorldLoom tab closes.
        Start-Process -FilePath $url
        $hostLauncher.WaitForExit()
        exit 0
    }
    $window = Start-GameWindow $browser
    try { $window.WaitForExit() } catch { }
    Start-Sleep -Seconds 2
    while ((Test-GameWindowOpen $browser) -and -not $hostLauncher.HasExited) { Start-Sleep -Seconds 1 }
    exit 0
} catch {
    Show-WorldWardError ('WorldLoom could not open: ' + $_.Exception.Message)
    exit 1
} finally {
    Stop-StartedHost $hostLauncher
    if ($held) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
