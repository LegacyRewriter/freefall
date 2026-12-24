# Ekram_AI_Brain — Systems-Echo-Structure Windows Setup & Health Check
# Run in Windows PowerShell: powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " Ekram_AI_Brain - Windows Local-First Setup & Health Check  " -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Check Python 3.11+
$pythonCmd = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    $pythonCmd = "py -3"
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonCmd = "python"
}

if (-not $pythonCmd) {
    Write-Host "[!] Python পাওয়া যায়নি। winget দিয়ে Python ইনস্টল করার নির্দেশ:" -ForegroundColor Yellow
    Write-Host "    winget install Python.Python.3.12" -ForegroundColor White
    exit 1
}

Write-Host "[1/4] Python সংস্করণ যাচাই করা হচ্ছে..." -ForegroundColor Green
Invoke-Expression "$pythonCmd --version"

# 2. Initialize local database in %LOCALAPPDATA%\EkramAIBrain
Write-Host "[2/4] লোকাল NVM ডেটাবেজ ও সিস্টেম স্ট্যাটাস যাচাই করা হচ্ছে..." -ForegroundColor Green
Invoke-Expression "$pythonCmd cli.py status"

# 3. Check Ollama (optional, for 100% offline local LLM)
Write-Host "[3/4] লোকাল Ollama (ঐচ্ছিক অফলাইন LLM) পরীক্ষা করা হচ্ছে..." -ForegroundColor Green
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    Write-Host "  [OK] Ollama ইনস্টল করা আছে। মডেল দেখুন: ollama list" -ForegroundColor Green
    Write-Host "  পরামর্শ (বাংলা+ইংরেজি হালকা লোকাল মডেল): ollama pull qwen2.5:3b" -ForegroundColor Cyan
} else {
    Write-Host "  [তথ্য] Ollama এখনো ইনস্টল করা নেই। অফলাইন লোকাল ব্রেইন মোড এখনই কাজ করবে।" -ForegroundColor Yellow
    Write-Host "  পূর্ণাঙ্গ অফলাইন LLM চাইলে চালান: winget install Ollama.Ollama && ollama pull qwen2.5:3b" -ForegroundColor White
}

# 4. Optional Desktop Shortcut
Write-Host "[4/4] ডেস্কটপ শর্টকাট তৈরি করতে চান? (Y/N): " -NoNewline -ForegroundColor Cyan
$ans = Read-Host
if ($ans -match "^[Yy]$") {
    $desktop = [Environment]::GetFolderPath("Desktop")
    $ws = New-Object -ComObject WScript.Shell
    $sc = $ws.CreateShortcut("$desktop\Ekram AI Brain.lnk")
    $sc.TargetPath = "$PSScriptRoot\run_windows.bat"
    $sc.WorkingDirectory = "$PSScriptRoot"
    $sc.Description = "Ekram_AI_Brain Local-First AI Dashboard"
    $sc.Save()
    Write-Host "  [OK] ডেস্কটপে 'Ekram AI Brain' শর্টকাট তৈরি হয়েছে!" -ForegroundColor Green
}

Write-Host ""
Write-Host "সব প্রস্তুত! চালু করতে run_windows.bat চাপুন অথবা রান করুন:" -ForegroundColor Green
Write-Host "  $pythonCmd cli.py serve --open-browser" -ForegroundColor White
