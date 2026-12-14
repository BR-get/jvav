#Requires -Version 5.1
<#
.SYNOPSIS
JVAV 27.8 Windows installer / environment manager bootstrapper.
.DESCRIPTION
Supports interactive wizard, silent defaults, channel selection, PATH conflict
detection, SHA256 verification, caching, version rollback, self-test, uninstall,
examples, shortcuts, and enevj installation.
#>
[CmdletBinding()]
param(
    [Alias('DefaultInstall')][switch]$Default,
    [Alias('InstallDirectory')][string]$InstallDir = '',
    [ValidateSet('nuitka-stable','pyinstaller-legacy')][string]$Channel = 'nuitka-stable',
    [ValidateSet('user','machine','none')][string]$PathScope = 'user',
    [switch]$NoPath,
    [switch]$Force,
    [switch]$SelfTest,
    [switch]$RepairPath,
    [switch]$Uninstall,
    [switch]$Rollback,
    [string]$CacheDir,
    [switch]$NoCache,
    [switch]$Samples,
    [switch]$NoSamples,
    [switch]$Shortcuts,
    [switch]$NoShortcuts,
    [Alias('NoEnevj')][switch]$SkipEnevj,
    [switch]$NoPrompt,
    [switch]$Preview,
    [switch]$PurgeLogs,
    [string]$LocalAssetDir = '',
    [switch]$SkipSha256Check,
    [string]$Runtime = 'jvav27-27.8',
    [string]$Version = '27.8'
)

$ErrorActionPreference = 'Stop'
$ReleaseTag = 'v27.8'
$BaseUrl = 'https://github.com/BR-get/jvav/releases/download/v27.8/'
$RuntimeName = ($Runtime -split '-')[0]
$Product = "JVAV $Version"
if ($Version -ne '27.8') {
    throw "-Version $Version is not supported by this installer build; expected 27.8."
}
if ($Samples) { $NoSamples = $false }
if ($Shortcuts) { $NoShortcuts = $false }

$Assets = @{
    'nuitka-stable' = @(
        @{ Asset='jvav.exe'; Alias='jvav.exe'; Sha256='9F4AA52FA3120CBB9527B6EF856A2493184AF2E0BBFA3BD11318C5925206A0CE'; Size=7.6; Kind='runtime' },
        @{ Asset='jvavpkg.exe'; Alias='jvavpkg.exe'; Sha256='A2206195C03C6ADAC7FE35B51C5891B1E5F8FD2D55B27F4E9550344F9FF7BE44'; Size=6.9; Kind='package-manager' },
        @{ Asset='enevj.exe'; Alias='enevj.exe'; Sha256='650CA258FA81CBC4E5CA9FAE4FAC195C2AB8A5D7812693670BEF8A11439FA916'; Size=4.2; Kind='environment-manager' }
    )
    'pyinstaller-legacy' = @(
        @{ Asset='jvav-pyinstaller.exe'; Alias='jvav.exe'; Sha256='7B34628743A3975C84513DA149CE8B98B30FC3F0DB36E78206F542965E5B41F3'; Size=10.0; Kind='runtime' },
        @{ Asset='jvavpkg-pyinstaller.exe'; Alias='jvavpkg.exe'; Sha256='26CFE5FBF317D759EE549835522F5B0A27ED118E70B535F5928F0CF20CE49612'; Size=9.1; Kind='package-manager' },
        @{ Asset='enevj.exe'; Alias='enevj.exe'; Sha256='650CA258FA81CBC4E5CA9FAE4FAC195C2AB8A5D7812693670BEF8A11439FA916'; Size=4.2; Kind='environment-manager' }
    )
}

function Write-Step($message) { Write-Host "`n==> $message" -ForegroundColor Cyan }
function Write-Info($message) { Write-Host $message }
function Write-Warn2($message) { Write-Host "WARN: $message" -ForegroundColor Yellow }
function Write-Fail($message) { throw $message }

function Get-IsAdmin {
    if ($IsLinux -or $IsMacOS) { return $false }
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    (New-Object Security.Principal.WindowsPrincipal($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Normalize-Path([string]$path) {
    if ([string]::IsNullOrWhiteSpace($path)) { return '' }
    $item = $path.Trim().TrimEnd('\','/')
    return $item.ToLowerInvariant()
}

function Get-PathEntries([string]$target) {
    if ($target -eq 'user') { return @(([Environment]::GetEnvironmentVariable('Path','User') -split ';' | Where-Object { $_ })) }
    if ($target -eq 'machine') { return @(([Environment]::GetEnvironmentVariable('Path','Machine') -split ';' | Where-Object { $_ })) }
    return @(([Environment]::GetEnvironmentVariable('Path','Process') -split ';' | Where-Object { $_ }))
}

function Add-PathEntry([string]$dir, [string]$scope) {
    if ($scope -eq 'none' -or $NoPath) { return 'none' }
    if ($scope -eq 'machine' -and -not (Get-IsAdmin)) {
        Write-Warn2 'Machine PATH requires administrator; using user PATH.'
        $scope = 'user'
    }
    $name = if ($scope -eq 'machine') { 'Machine' } else { 'User' }
    $entries = @(Get-PathEntries $name)
    $normalized = @($entries | ForEach-Object { Normalize-Path $_ })
    if ($normalized -notcontains (Normalize-Path $dir)) {
        $updated = ($entries + $dir) -join ';'
        [Environment]::SetEnvironmentVariable('Path', $updated, $name)
        Write-Info "Added to $scope PATH: $dir"
    } else {
        Write-Info "PATH already configured: $dir"
    }
    $env:Path = "$dir;$($env:Path)"
    return $scope
}

function Remove-PathEntry([string]$dir) {
    foreach ($scope in @('User','Machine')) {
        if ($scope -eq 'Machine' -and -not (Get-IsAdmin)) { continue }
        $entries = @(Get-PathEntries $scope.ToLower())
        $target = Normalize-Path $dir
        $kept = @($entries | Where-Object { (Normalize-Path $_) -ne $target })
        [Environment]::SetEnvironmentVariable('Path', ($kept -join ';'), $scope)
    }
}

function Test-Writable([string]$dir) {
    try {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        $probe = Join-Path $dir ('.jvav-probe-' + [guid]::NewGuid().ToString('N'))
        [IO.File]::WriteAllText($probe, 'ok')
        Remove-Item -Force $probe
        return $true
    } catch { return $false }
}

function Get-CandidateScore([string]$dir) {
    $score = 0
    if (-not (Test-Writable $dir)) { return -10000 }
    if (Test-Path (Join-Path $dir 'install.json')) { $score += 100 }
    $allPath = @(Get-PathEntries 'user') + @(Get-PathEntries 'machine') + @(Get-PathEntries 'process')
    if ($allPath | Where-Object { (Normalize-Path $_) -eq (Normalize-Path $dir) }) { $score += 80 }
    $drive = (Get-Item $dir).PSDrive.Name
    $systemDrive = $env:SystemDrive.TrimEnd(':')
    if ($drive -ne $systemDrive) { $score += 50 } else { $score -= 30 }
    try {
        $vol = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='${drive}:'"
        $freeGb = $vol.FreeSpace / 1GB
        if ($freeGb -ge 1) { $score += 30 }
        if ($vol.FileSystem -eq 'NTFS') { $score += 10 }
        if ($vol.FileSystem -eq 'exFAT') { $score -= 25 }
        if ($vol.FreeSpace / $vol.Size -lt 0.1) { $score -= 20 }
    } catch {}
    return $score
}

function Get-DefaultInstallBase {
    $candidates = @()
    $envEntry = @(Get-PathEntries 'user') + @(Get-PathEntries 'machine') + @(Get-PathEntries 'process') |
        Where-Object { $_ -match 'jvav' } | Select-Object -First 1
    if ($envEntry -and $envEntry -match '(?i)\\bin\\?$') {
        $envEntry = Split-Path -Parent $envEntry.TrimEnd('\')
    }
    if ($envEntry) { $candidates += $envEntry }
    $candidates += 'D:\jvav'
    foreach ($drive in (Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3")) {
        $root = $drive.DeviceID
        if ($root -ne ($env:SystemDrive + '\')) { $candidates += (Join-Path $root 'jvav') }
    }
    $candidates += (Join-Path $env:LOCALAPPDATA 'Programs\JVAV')
    $scored = @()
    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        $score = Get-CandidateScore $candidate
        if ($score -gt -1000) { $scored += [pscustomobject]@{ Path=$candidate; Score=$score } }
    }
    $best = $scored | Sort-Object Score -Descending | Select-Object -First 1
    if (-not $best) { Write-Fail 'No writable install location found.' }
    Write-Info ("Selected install base: {0} (score {1})" -f $best.Path, $best.Score)
    return $best.Path
}

function Assert-SafeInstallBase([string]$base) {
    if ([string]::IsNullOrWhiteSpace($base)) { Write-Fail 'Install base is empty.' }
    $full = [IO.Path]::GetFullPath($base).TrimEnd('\','/')
    $root = [IO.Path]::GetPathRoot($full).TrimEnd('\','/')
    if ($full -eq $root) { Write-Fail "Refusing drive root as install base: $base" }

    $denied = @(
        $env:SystemRoot,
        $env:USERPROFILE,
        $env:LOCALAPPDATA,
        $env:APPDATA,
        ${env:ProgramFiles},
        ${env:ProgramFiles(x86)}
    ) | Where-Object { $_ } | ForEach-Object { [IO.Path]::GetFullPath($_).TrimEnd('\','/') }
    foreach ($blocked in $denied) {
        if ($full -eq $blocked -or $full.StartsWith($blocked + '\', [StringComparison]::OrdinalIgnoreCase)) {
            Write-Fail "Refusing protected install base: $base"
        }
    }

    $current = $full
    while ($current) {
        if (Test-Path -LiteralPath $current) {
            $item = Get-Item -LiteralPath $current -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                Write-Fail "Refusing install base through symlink/junction: $current"
            }
            try {
                $target = [IO.DirectoryInfo]::new($current).ResolveLinkTarget($true)
                if ($target) { Write-Fail "Refusing install base through link target: $current" }
            } catch {}
        }
        $parent = Split-Path -Parent $current
        if (-not $parent -or $parent -eq $current) { break }
        $current = $parent
    }
    return $full
}

function Get-InstallState([string]$base) {
    $path = Join-Path $base 'install.json'
    if (-not (Test-Path $path)) { return $null }
    try {
        return (Get-Content $path -Raw | ConvertFrom-Json)
    } catch {
        Write-Warn2 "install.json is unreadable; treating it as absent: $_"
        return $null
    }
}

function Save-InstallState([string]$base, $state) {
    $json = $state | ConvertTo-Json -Depth 6
    [IO.File]::WriteAllText((Join-Path $base 'install.json'), $json, [Text.UTF8Encoding]::new($false))
}

function Get-Sha256([string]$path) {
    if ($PSVersionTable.PSVersion.Major -ge 7) {
        $hash = (Get-FileHash -Algorithm SHA256 $path).Hash
    } else {
        $hash = (Get-FileHash -Algorithm SHA256 $path).Hash
    }
    return $hash.ToUpperInvariant()
}

function Download-Asset($asset, [string]$cacheRoot) {
    $cachePath = if ($cacheRoot) { Join-Path $cacheRoot $asset.Asset } else { $null }
    if ($cachePath -and (Test-Path $cachePath)) {
        $sha = Get-Sha256 $cachePath
        if ($asset.Sha256 -and $sha -ne $asset.Sha256) { Remove-Item -Force $cachePath }
    }
    $temp = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N') + '-' + $asset.Asset)
    try {
        if ($LocalAssetDir) {
            $local = Join-Path $LocalAssetDir $asset.Asset
            if (-not (Test-Path $local -PathType Leaf)) { Write-Fail "Local asset not found: $local" }
            Copy-Item -Force $local $temp
            Write-Info "Local asset: $local"
        } elseif ($cachePath -and (Test-Path $cachePath)) {
            Copy-Item $cachePath $temp
            Write-Info "Cache hit: $($asset.Asset)"
        } else {
            Invoke-WebRequest -UseBasicParsing -Uri ($BaseUrl + $asset.Asset) -OutFile $temp -TimeoutSec 120
        }
        $bytes = [IO.File]::ReadAllBytes($temp)
        if ($bytes.Length -lt 2 -or $bytes[0] -ne 0x4D -or $bytes[1] -ne 0x5A) { Write-Fail "Invalid PE header: $($asset.Asset)" }
        $sha = Get-Sha256 $temp
        if ($asset.Sha256 -and $sha -ne $asset.Sha256 -and -not $SkipSha256Check) {
            Write-Fail "SHA256 mismatch for $($asset.Asset): $sha"
        }
        if ($asset.Sha256 -and $sha -ne $asset.Sha256) {
            Write-Warn2 "SHA256 differs from release.json for $($asset.Asset): $sha (skip check requested)"
        }
        if ($cacheRoot) {
            New-Item -ItemType Directory -Force -Path $cacheRoot | Out-Null
            Copy-Item -Force $temp (Join-Path $cacheRoot $asset.Asset)
        }
        return $temp
    } catch {
        if (Test-Path $temp) { Remove-Item -Force $temp }
        throw
    }
}

function Test-FileLocked([string]$path) {
    if (-not (Test-Path $path)) { return $false }
    try {
        $stream = [IO.File]::Open($path, 'Open', 'ReadWrite', 'None')
        $stream.Close()
        return $false
    } catch { return $true }
}

function Install-Selected([string]$base, [string]$selectedChannel) {
    $base = Assert-SafeInstallBase $base
    Write-Step "Installing $Product ($selectedChannel)"
    $bin = Join-Path $base 'bin'
    $versionDir = Join-Path $base "versions/$RuntimeName/$selectedChannel/$Version"
    New-Item -ItemType Directory -Force -Path $bin, $versionDir | Out-Null
    $cacheRoot = if ($NoCache) { $null } else { if ($CacheDir) { $CacheDir } else { Join-Path $base 'cache' } }
    $state = Get-InstallState $base
    $previous = if ($state) { $state.CurrentVersionDir } else { $null }
    $oldFiles = @{}
    $newFiles = @()
    foreach ($name in @('jvav.exe','jvavpkg.exe','enevj.exe')) {
        $target = Join-Path $bin $name
        if ((Test-Path $target) -and (Test-FileLocked $target) -and -not $Force) {
            Write-Fail "$target is in use. Close the process or use -Force."
        }
        if (Test-Path $target) {
            Copy-Item $target (Join-Path $versionDir "backup-$name") -Force
            $oldFiles[$name] = $target
        } else {
            $newFiles += $target
        }
    }
    try {
        foreach ($asset in $Assets[$selectedChannel]) {
            if ($asset.Kind -eq 'environment-manager' -and $SkipEnevj) { continue }
            $downloaded = Download-Asset $asset $cacheRoot
            Copy-Item -Force $downloaded (Join-Path $versionDir $asset.Asset)
            Copy-Item -Force $downloaded (Join-Path $bin $asset.Alias)
            Remove-Item -Force $downloaded
            Write-Info "Installed $($asset.Alias) from $($asset.Asset)"
        }
    } catch {
        foreach ($target in $newFiles) {
            if (Test-Path $target) { Remove-Item -Force $target }
        }
        foreach ($entry in $oldFiles.GetEnumerator()) {
            if (Test-Path (Join-Path $versionDir ("backup-" + $entry.Key))) {
                Copy-Item -Force (Join-Path $versionDir ("backup-" + $entry.Key)) $entry.Value
            }
        }
        throw
    }
    $actualScope = if ($NoPath) { 'none' } else { Add-PathEntry $bin $PathScope }
    $newState = [ordered]@{
        Product = $Product
        Version = $Version
        ReleaseTag = $ReleaseTag
        Channel = $selectedChannel
        InstallBase = $base
        BinDir = $bin
        CurrentVersionDir = $versionDir
        PreviousVersionDir = $previous
        PathScope = $actualScope
        InstalledAt = (Get-Date).ToString('o')
    }
    Save-InstallState $base $newState
    Write-Info "Install complete: $bin"
}

function Invoke-SelfTest([string]$base) {
    Write-Step 'Self-test'
    $bin = Join-Path $base 'bin'
    $env:Path = "$bin;$($env:Path)"
    foreach ($cmd in @(@('jvav','info'), @('jvavpkg','list'), @('enevj','--version'))) {
        try {
            & $cmd[0] @($cmd[1]) | Out-Host
            if ($LASTEXITCODE -ne 0) { Write-Warn2 "Self-test exit ${LASTEXITCODE}: $($cmd[0]) $($cmd[1])" }
            else { Write-Info "OK: $($cmd[0]) $($cmd[1])" }
        } catch { Write-Warn2 "Self-test failed: $($cmd[0]) $($cmd[1]) - $_" }
    }
}

function Copy-Examples([string]$base) {
    if ($NoSamples) { return }
    if (-not $PSScriptRoot) {
        Write-Warn2 'examples/ not available in irm|iex mode; skipping samples.'
        return
    }
    $source = Join-Path $PSScriptRoot 'examples'
    if (-not (Test-Path $source)) { Write-Warn2 'examples/ not found; skipping samples.'; return }
    try { Copy-Item -Recurse -Force $source (Join-Path $base 'examples'); Write-Info 'Examples installed.' }
    catch { Write-Warn2 "Examples install failed: $_" }
}

function New-Shortcuts([string]$base) {
    if ($NoShortcuts) { return }
    try {
        $start = [Environment]::GetFolderPath('StartMenu')
        $dir = Join-Path $start 'Programs\JVAV'
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        $shell = New-Object -ComObject WScript.Shell
        $repl = $shell.CreateShortcut((Join-Path $dir 'JVAV REPL.lnk'))
        $repl.TargetPath = Join-Path $base 'bin\jvav.exe'
        $repl.Save()
        $docs = Join-Path $dir 'JVAV Documentation.url'
        [IO.File]::WriteAllText($docs, "[InternetShortcut]`r`nURL=https://jvav-with-u.top/help.html`r`n", [Text.UTF8Encoding]::new($false))
        Write-Info 'Start menu shortcuts created.'
    } catch { Write-Warn2 "Shortcut creation failed: $_" }
}

function Invoke-Rollback([string]$base) {
    $base = Assert-SafeInstallBase $base
    $state = Get-InstallState $base
    if (-not $state -or -not $state.PreviousVersionDir -or -not (Test-Path $state.PreviousVersionDir)) {
        Write-Fail 'No previous version available for rollback.'
    }
    $bin = Join-Path $base 'bin'
    Get-ChildItem $state.PreviousVersionDir -Filter '*.exe' |
        Where-Object { $_.Name -notlike 'backup-*' } |
        ForEach-Object { Copy-Item -Force $_.FullName (Join-Path $bin $_.Name) }
    $state.CurrentVersionDir, $state.PreviousVersionDir = $state.PreviousVersionDir, $state.CurrentVersionDir
    Save-InstallState $base $state
    Write-Info "Rolled back to $($state.CurrentVersionDir)"
}

function Invoke-Uninstall([string]$base) {
    $base = Assert-SafeInstallBase $base
    $state = Get-InstallState $base
    if (-not $state -and -not $Force) {
        Write-Fail "No install.json in $base; use -Force only if you are sure this is a JVAV install."
    }
    Write-Step "Uninstalling from $base"
    if (-not $Force) {
        $answer = Read-Host "Remove $base and PATH entries? [y/N]"
        if ($answer -notmatch '^[yY]') { Write-Info 'Cancelled.'; return }
    }
    Remove-PathEntry (Join-Path $base 'bin')
    $start = [Environment]::GetFolderPath('StartMenu')
    $shortcutDir = Join-Path $start 'Programs\JVAV'
    if (Test-Path $shortcutDir) { Remove-Item -Recurse -Force $shortcutDir }
    if ($PurgeLogs) {
        $logDir = Join-Path $env:USERPROFILE '.enevj\logs'
        if (Test-Path $logDir) { Remove-Item -Recurse -Force $logDir }
    }
    if (Test-Path $base) { Remove-Item -Recurse -Force $base }
    Write-Info "Uninstalled. Logs remain at $env:USERPROFILE\.enevj\logs"
}

function Repair-Path([string]$base) {
    $base = Assert-SafeInstallBase $base
    Add-PathEntry (Join-Path $base 'bin') $PathScope | Out-Null
    Write-Info 'PATH repair complete. Reopen the terminal to refresh PATH.'
}

function Show-Menu {
    Write-Host "`n$Product installer" -ForegroundColor Cyan
    Write-Host '1) Quick install (recommended, Nuitka)'
    Write-Host '2) Custom install'
    Write-Host '3) Repair PATH / shortcuts'
    Write-Host '4) Rollback'
    Write-Host '5) Uninstall'
    Write-Host '6) Show release information'
    Write-Host '0) Exit'
}

$base = if ($InstallDir) { Assert-SafeInstallBase $InstallDir } else { Assert-SafeInstallBase (Get-DefaultInstallBase) }
if ($Preview) { Write-Warn2 '-Preview is not available in this release; using default channel.' }
if ($NoPrompt) { $Default = $true }
if ($Uninstall) { Invoke-Uninstall $base; return }
if ($RepairPath) { Repair-Path $base; return }
if ($Rollback) { Invoke-Rollback $base; return }

if (-not $Default) {
    Show-Menu
    $choice = Read-Host 'Choose an option'
    switch ($choice) {
        '1' { $Default = $true }
        '2' {
            $Channel = Read-Host "Channel [nuitka-stable/pyinstaller-legacy] (default: $Channel)"
            if (-not $Channel) { $Channel = 'nuitka-stable' }
            while ($Channel -notin @('nuitka-stable', 'pyinstaller-legacy')) {
                $Channel = Read-Host 'Channel must be nuitka-stable or pyinstaller-legacy'
            }
            $custom = Read-Host "Install directory (default: $base)"
            if ($custom) { $base = Assert-SafeInstallBase $custom }
            $PathScope = Read-Host 'PATH scope [user/machine/none] (default: user)'
            if (-not $PathScope) { $PathScope = 'user' }
            while ($PathScope -notin @('user', 'machine', 'none')) {
                $PathScope = Read-Host 'PATH scope must be user, machine, or none'
            }
            $Default = $true
        }
        '3' { Repair-Path $base; return }
        '4' { Invoke-Rollback $base; return }
        '5' { Invoke-Uninstall $base; return }
        '6' { Write-Info "$Product | $ReleaseTag | $BaseUrl"; return }
        default { Write-Info 'Exit.'; return }
    }
}

Install-Selected $base $Channel
Copy-Examples $base
New-Shortcuts $base
if ($SelfTest) { Invoke-SelfTest $base }
Write-Host "`nDone. Reopen PowerShell if jvav/jvavpkg/enevj are not found." -ForegroundColor Green




