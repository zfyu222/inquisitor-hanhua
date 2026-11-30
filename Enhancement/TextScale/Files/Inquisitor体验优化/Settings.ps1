param(
    [ValidateSet('apply','restore','status','defaults')][string]$Action = 'apply',
    [ValidateRange(100,300)][int]$Percent = 200,
    [ValidateRange(1,100)][int]$Step = 20,
    [string]$GameRoot
)
$ErrorActionPreference = 'Stop'
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json

function Get-Digest([string]$Path) {
    if ([IO.File]::Exists($Path)) {
        $stream = [IO.File]::OpenRead($Path)
        $sha = [Security.Cryptography.SHA256]::Create()
        try { return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant() }
        finally { $sha.Dispose(); $stream.Dispose() }
    }
}

function Save-Selection($Value) {
    $temp = Join-Path $stateDir ([IO.Path]::GetRandomFileName())
    try {
        [IO.File]::WriteAllText($temp, ($Value | ConvertTo-Json -Compress))
        if ([IO.File]::Exists($statePath)) { [IO.File]::Replace($temp, $statePath, [NullString]::Value) }
        else { [IO.File]::Move($temp, $statePath) }
    } finally { [IO.File]::Delete($temp) }
}

function Read-Selection {
    if ([IO.File]::Exists($statePath)) {
        Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json
    }
}

function Get-PatchStatus {
    $result = [ordered]@{ state='unknown'; percent=100; step=20 }
    try {
        $saved = Read-Selection
        if ([int]$saved.percent -in (100..300)) { $result.percent = [int]$saved.percent }
        if ([int]$saved.step -in (1..100)) { $result.step = [int]$saved.step }
        $exeHash = Get-Digest $exe
        if (!$exeHash) {
            $result.state = 'missing_game'
            return $result
        }
        $overlayHash = Get-Digest $target
        $legacy = $false
        foreach ($item in $manifest.legacy.PSObject.Properties) {
            $hash = Get-Digest (Join-Path $game $item.Name)
            if ($hash) {
                if ($hash -notin $item.Value) { return $result }
                $legacy = $true
            }
        }
        if ($exeHash -eq $manifest.exe_sha256 -and !$overlayHash -and !$legacy) {
            $result.state = 'not_installed'
        } elseif ($exeHash -eq $saved.exe_sha256 -and $saved.version -eq $manifest.runtime_version -and
                  !$overlayHash -and !$legacy) {
            $result.state = 'installed'
        } elseif (($exeHash -eq $manifest.exe_sha256 -or $exeHash -eq $saved.exe_sha256) -and
                  (($overlayHash -and $overlayHash -eq $saved.sha256) -or (!$overlayHash -and $legacy))) {
            $result.state = 'legacy'
        } elseif ($exeHash -eq $saved.exe_sha256 -and $saved.version -eq '1.4' -and
                  !$overlayHash -and !$legacy) {
            $result.state = 'legacy'
        }
    } catch { }
    return $result
}

function Publish-Changes($Changes) {
    $applied = [Collections.Generic.List[object]]::new()
    try {
        if (Get-Process -Name Inquisitor -ErrorAction SilentlyContinue) { throw '请先退出 Inquisitor，再应用设置。' }
        foreach ($change in $Changes) {
            $change.Undo = $change.Path + '.' + [IO.Path]::GetRandomFileName()
            if ($change.Source) {
                if ([IO.File]::Exists($change.Path)) { [IO.File]::Replace($change.Source, $change.Path, $change.Undo) }
                else { [IO.File]::Move($change.Source, $change.Path) }
            } else {
                [IO.File]::Move($change.Path, $change.Undo)
            }
            $applied.Add($change)
            if ((Get-Digest $change.Path) -ne $change.Hash) { throw '补丁文件写入校验失败。' }
        }
    } catch {
        for ($i = $applied.Count - 1; $i -ge 0; $i--) {
            $change = $applied[$i]
            if (![IO.File]::Exists($change.Undo)) { [IO.File]::Delete($change.Path) }
            elseif ([IO.File]::Exists($change.Path)) {
                [IO.File]::Replace($change.Undo, $change.Path, [NullString]::Value)
            } else {
                [IO.File]::Move($change.Undo, $change.Path)
            }
        }
        throw
    }
    foreach ($change in $applied) { [IO.File]::Delete($change.Undo) }
}

function Set-TextScale([int]$Value) {
    if (Get-Process -Name Inquisitor -ErrorAction SilentlyContinue) { throw '请先退出 Inquisitor，再应用设置。' }
    if (![IO.File]::Exists($exe)) { throw '请将补丁解压到受支持的 Inquisitor 游戏根目录。' }
    $null = [IO.Directory]::CreateDirectory($stateDir)
    $lock = [IO.File]::Open((Join-Path $stateDir 'operation.lock'), 'OpenOrCreate', 'Write', 'None')
    try {
        $saved = Read-Selection
        $current = Get-Digest $target
        $currentExe = Get-Digest $exe
        if ($currentExe -notin @($manifest.exe_sha256, $saved.exe_sha256, $saved.previous_exe_sha256)) {
            throw '游戏执行文件版本不受支持，或已被其他补丁修改。'
        }
        if ($current -and $current -notin @($saved.sha256, $saved.previous_sha256)) {
            throw '发现无法识别的字号资源。请检查 Game/04_inquisitor_text_scale.dat。'
        }
        $legacy = foreach ($item in $manifest.legacy.PSObject.Properties) {
            $path = Join-Path $game $item.Name
            $hash = Get-Digest $path
            if ($hash) {
                if ($hash -notin $item.Value) { throw ('无法识别旧字体补丁文件 ' + $item.Name) }
                [pscustomobject]@{ Path = $path; Hash = $hash; Name = $item.Name }
            }
        }
        if ($Action -eq 'defaults' -and $currentExe -eq $manifest.exe_sha256 -and !$current -and !$legacy) {
            Save-Selection @{percent=100; step=20}
            return
        }
        $exeBackup = Join-Path $stateDir 'Inquisitor.exe.original'
        $exeTemp = Join-Path $game ([IO.Path]::GetRandomFileName())
        try {
            if ($Action -ne 'restore' -or $currentExe -ne $manifest.exe_sha256) {
                if (![IO.File]::Exists($exeBackup) -and $currentExe -eq $manifest.exe_sha256) {
                    [IO.File]::Copy($exe, $exeTemp)
                    if ((Get-Digest $exeTemp) -ne $manifest.exe_sha256) { throw '原始执行文件备份校验失败。' }
                    [IO.File]::Move($exeTemp, $exeBackup)
                }
                if ((Get-Digest $exeBackup) -ne $manifest.exe_sha256) { throw '找不到完整的原始执行文件备份。' }
            }
            $changes = [Collections.Generic.List[object]]::new()
            if ($Action -eq 'restore') {
                if ($currentExe -ne $manifest.exe_sha256) {
                    [IO.File]::Copy($exeBackup, $exeTemp)
                    $changes.Add([pscustomobject]@{Path=$exe; Source=$exeTemp; Hash=$manifest.exe_sha256; Undo=$null})
                }
                if ($current) {
                    $changes.Add([pscustomobject]@{Path=$target; Source=$null; Hash=$null; Undo=$null})
                }
                Publish-Changes $changes
                if ([int]$saved.percent -in (100..300)) {
                    $savedStep = if ([int]$saved.step -in (1..100)) { [int]$saved.step } else { 20 }
                    Save-Selection @{percent=[int]$saved.percent; step=$savedStep}
                } else {
                    [IO.File]::Delete($statePath)
                }
            } else {
                $base = Get-Digest $chinese
                if ($base -notin $manifest.chinese_sha256) { throw '请先安装 Inquisitor 子非鱼汉化 v1.0 或 v1.1。' }
                if ($current -or $currentExe -ne $saved.exe_sha256 -or $Value -ne $saved.percent -or
                    $Step -ne $saved.step -or $base -ne $saved.base_sha256 -or $saved.version -ne $manifest.runtime_version) {
                    $payload = Join-Path $PSScriptRoot 'runtime.bin'
                    if ((Get-Digest $payload) -ne $manifest.runtime_sha256) { throw '补丁载荷校验失败，请重新解压。' }
                    if (!('InquisitorRuntimeScale' -as [type])) { Add-Type -Path (Join-Path $PSScriptRoot 'RuntimeScale.cs') }
                    [InquisitorRuntimeScale]::Build($exeBackup, $exeTemp, $payload, $Value, $Step)
                    if ((Get-Digest $chinese) -ne $base) { throw '汉化资源在应用过程中发生了变化，请重试。' }
                    $newExe = Get-Digest $exeTemp
                    Save-Selection @{version=$manifest.runtime_version; percent=$Value; step=$Step; previous_sha256=$current;
                        base_sha256=$base; exe_sha256=$newExe; previous_exe_sha256=$currentExe}
                    if ($current) { $changes.Add([pscustomobject]@{Path=$target; Source=$null; Hash=$null; Undo=$null}) }
                    $changes.Add([pscustomobject]@{Path=$exe; Source=$exeTemp; Hash=$newExe; Undo=$null})
                    Publish-Changes $changes
                }
            }
        } finally {
            [IO.File]::Delete($exeTemp)
        }
        foreach ($file in $legacy) {
            $backup = Join-Path $stateDir ($file.Name + '.' + $file.Hash + '.bak')
            if ((Get-Digest $backup) -eq $file.Hash) { [IO.File]::Delete($file.Path) }
            else { [IO.File]::Move($file.Path, $backup) }
        }
    } finally { $lock.Dispose() }
}

if (!$GameRoot) { $GameRoot = Join-Path $PSScriptRoot '..' }
$GameRoot = [IO.Path]::GetFullPath($GameRoot)
$game = Join-Path $GameRoot 'Game'
$exe = Join-Path $game 'Inquisitor.exe'
$chinese = Join-Path $game '03_zh.dat'
$target = Join-Path $game '04_inquisitor_text_scale.dat'
$stateDir = Join-Path $GameRoot '.zfy-inquisitor-text-scale'
$statePath = Join-Path $stateDir 'selection.json'

[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
try {
    if ($Action -eq 'status') {
        Get-PatchStatus | ConvertTo-Json -Compress
        return
    }
    if ($Action -in @('restore','defaults')) { $Percent = 100 }
    if ($Action -eq 'defaults') { $Step = 20 }
    Set-TextScale $Percent
    Write-Output "Text scale: ${Percent}%"
} catch {
    Write-Output $_.Exception.Message
    exit 1
}
