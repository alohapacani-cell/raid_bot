# Shows which files WOULD vs WOULD NOT be committed (respects .gitignore)
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

$ignorePatterns = @(
    'venv/', '.venv/', '__pycache__/', '/logs/', 'data/backups/',
    '.db-shm', '.db-wal', '.pyc', '.pyo', '.idea/', '.vscode/'
)

function Test-Ignored($rel) {
    if ($rel -eq '.env') { return $true }
    if ($rel -like '.env.local' -or $rel -like '.env.*.local') { return $true }
    if ($rel -like '*.db') { return $true }
    if ($rel -like 'logs/*' -and $rel -ne 'logs/.gitkeep') { return $true }
    foreach ($p in $ignorePatterns) {
        if ($rel -like "*$p*") { return $true }
    }
    return $false
}

$all = Get-ChildItem -Recurse -File -Force | Where-Object {
    $_.FullName -notmatch '\\venv\\|\\\.venv\\'
}
$included = @()
$excluded = @()

foreach ($f in $all) {
    $rel = $f.FullName.Substring($root.Length + 1).Replace('\', '/')
    if (Test-Ignored $rel) { $excluded += $rel } else { $included += $rel }
}

Write-Host "=== WILL BE UPLOADED ($($included.Count) files) ===" -ForegroundColor Green
$included | Sort-Object | ForEach-Object { Write-Host "  + $_" }

Write-Host ""
Write-Host "=== WILL NOT be uploaded ($($excluded.Count) files) ===" -ForegroundColor Yellow
$excluded | Sort-Object | ForEach-Object { Write-Host "  - $_" }
