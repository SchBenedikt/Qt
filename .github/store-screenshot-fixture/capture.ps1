$ErrorActionPreference = 'Stop'
$root = Resolve-Path "$PSScriptRoot"
$output = Join-Path $PWD 'store-screenshots'
New-Item -ItemType Directory -Force $output | Out-Null
$settings = Join-Path $env:RUNNER_TEMP 'aloha-screenshot-settings'
New-Item -ItemType Directory -Force "$settings/Nextcloud" | Out-Null
$env:ALOHA_SETTINGS_DIR = $settings
$env:QT_QPA_PLATFORM = 'windows'
$env:QT_FORCE_STDERR_LOGGING = '1'
$env:QT_SCALE_FACTOR = '1'
$env:SSL_CERT_FILE = Join-Path $root 'demo.crt'
$env:QT_LOGGING_RULES = 'qt.network.ssl.warning=true'
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class NativeWindow {
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int index);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern bool IsZoomed(IntPtr hWnd);
    [DllImport("user32.dll", SetLastError=true)] public static extern bool GetClientRect(IntPtr hWnd, out RECT rect);
}
'@
[NativeWindow]::SetProcessDPIAware() | Out-Null
$screenWidth = [NativeWindow]::GetSystemMetrics(0)
$screenHeight = [NativeWindow]::GetSystemMetrics(1)
Write-Host "Capture display: ${screenWidth}x${screenHeight}"
if ($screenWidth -lt 1920 -or $screenHeight -lt 1080) { throw 'Full-HD display not available' }
$exe = Join-Path $PWD 'build/bin/alohasocial.exe'
$cases = @(
    @{Name='01-Photo-Gallery';Theme='dark';Args=@('--mode','2')},
    @{Name='02-Timeline-and-Discussion';Theme='dark';Args=@('--open-first-thread')},
    @{Name='03-Timeline';Theme='light';Args=@()},
    @{Name='04-Photo-Viewer';Theme='dark';Args=@('--mode','2','--open-media')}
)
foreach ($lang in @('de','en')) {
    $env:DEMO_LANG = $lang
    $env:ALOHA_LANG = $lang
    $langName = if ($lang -eq 'de') { 'German' } else { 'English' }
    $dest = Join-Path $output $langName
    New-Item -ItemType Directory -Force $dest | Out-Null
    $serverLog = Join-Path $output "$lang-server.log"
    $server = Start-Process python -ArgumentList @('-u', (Join-Path $root 'demo.py')) -PassThru -RedirectStandardOutput $serverLog -RedirectStandardError "$serverLog.stderr"
    try {
        $ready = $false
        for ($i=0; $i -lt 40; $i++) {
            if ($server.HasExited) { Get-Content "$serverLog.stderr"; throw 'Demo server exited' }
            try {
                $response = Invoke-RestMethod 'https://127.0.0.1:19473/api/v2/instance' -TimeoutSec 2
                if ($response.title -eq 'Aloha Demo') { $ready=$true; break }
            } catch { Start-Sleep -Milliseconds 500 }
        }
        if (!$ready) { throw 'Trusted localhost fixture not reachable' }
        foreach ($case in $cases) {
            # Fresh app settings; no real user accounts or tokens in this VM.
            Set-Content "$settings/Nextcloud/Aloha Social.ini" -Encoding ascii -Value @('[appearance]', "colourScheme=$($case.Theme)", 'showCounts=true')
            $png = Join-Path $dest "$($case.Name).png"
            $log = Join-Path $output "$lang-$($case.Name).log"
            $appArgs = @('--screenshot',$png,'--connect','https://127.0.0.1:19473') + $case.Args
            $app = Start-Process $exe -PassThru -RedirectStandardError $log -ArgumentList $appArgs
            try {
                # Maximize the actual native app and verify its physical client
                # area before Aloha's unchanged screenshot tool grabs the scene.
                $maximized = $false
                for ($i=0; $i -lt 28; $i++) {
                    if ($app.HasExited) { break }
                    $app.Refresh()
                    $hwnd = $app.MainWindowHandle
                    if ($hwnd -ne [IntPtr]::Zero) {
                        if (![NativeWindow]::IsZoomed($hwnd)) {
                            [NativeWindow]::ShowWindow($hwnd, 3) | Out-Null
                        }
                        $rect = New-Object NativeWindow+RECT
                        if ([NativeWindow]::GetClientRect($hwnd, [ref]$rect)) {
                            $w = $rect.Right - $rect.Left
                            $h = $rect.Bottom - $rect.Top
                            if ([NativeWindow]::IsZoomed($hwnd) -and $w -ge 1600 -and $h -ge 850) {
                                Write-Host "Maximized native window: ${w}x${h} ($($case.Name), $lang)"
                                $maximized = $true
                                break
                            }
                        }
                    }
                    Start-Sleep -Milliseconds 250
                }
                if (!$maximized) { throw "Native application did not maximize to desktop dimensions: $($case.Name)" }
                if (!$app.WaitForExit(90000)) { throw "Screenshot timed out: $($case.Name)" }
                if ($app.ExitCode -ne 0 -or !(Test-Path $png)) { Get-Content $log; throw "Screenshot failed: $($case.Name)" }
                python -c "from PIL import Image; import sys; im=Image.open(sys.argv[1]); print(im.size); assert im.width >= 1600 and im.height >= 850 and im.width / im.height > 1.65, im.size" $png
                if ($LASTEXITCODE -ne 0) { throw "Screenshot resolution below recommendation: $png" }
            } finally { if (!$app.HasExited) {$app.Kill(); $app.WaitForExit()} }
        }
        if (!(Select-String -Quiet -Path "$serverLog.stderr" -Pattern '/api/v1/timelines/')) { throw 'No genuine timeline requests observed' }
    } finally { if (!$server.HasExited) { $server.Kill(); $server.WaitForExit() } }
}
Copy-Item "$root/sources.json" "$output/PHOTO-SOURCES.json"
'Workflow uses unchanged app source from AlohaSocial/Desktop commit 71b93a73499d79891f7d1755c6e0eea4084b1e86, rendered by its native Windows Qt executable. Fictitious accounts, local HTTPS fixture, licensed real photographs. UI screenshots are generated by the actual app, not mockups.' | Set-Content "$output/PROVENANCE.txt" -Encoding utf8
