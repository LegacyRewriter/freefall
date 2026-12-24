# Cleanly push this folder into your GitHub repository: LegacyRewriter/Systems-Echo-Structure (main)
# This ALSO removes the duplicate wrong-case 'Readme.md' file so GitHub renders README.md properly.
# Run in Windows PowerShell: powershell -ExecutionPolicy Bypass -File .\sync_to_github_echo.ps1

param(
    [string]$RepoUrl = "https://github.com/LegacyRewriter/Systems-Echo-Structure.git",
    [string]$CommitMessage = "Build working Ekram_AI_Brain local-first engine & Windows dashboard"
)

$ErrorActionPreference = "Stop"
$SourceDir = $PSScriptRoot
$TempDir = Join-Path $env:TEMP ("Systems-Echo-Structure-" + [guid]::NewGuid().ToString("N").Substring(0, 8))

Write-Host "[1/5] ক্লিন টেম্প ডিরেক্টরিতে রিপোজিটরি ক্লোন করা হচ্ছে: $RepoUrl" -ForegroundColor Cyan
git clone $RepoUrl $TempDir

Set-Location $TempDir

Write-Host "[2/5] পুরনো ভুল নামের Readme.md থাকলে সরানো হচ্ছে (যাতে README.md ঠিকভাবে দেখায়)..." -ForegroundColor Cyan
if (Test-Path "Readme.md") {
    git rm -f "Readme.md"
}

Write-Host "[3/5] নতুন কার্যকর সোর্স কোড ও উইন্ডোজ স্ক্রিপ্ট কপি করা হচ্ছে..." -ForegroundColor Cyan
Get-ChildItem -Path $SourceDir -Force | Where-Object {
    $_.Name -notin @(".git", "data", "__pycache__")
} | ForEach-Object {
    Copy-Item -Path $_.FullName -Destination (Join-Path $TempDir $_.Name) -Recurse -Force
}

Write-Host "[4/5] পরিবর্তন কমিট করা হচ্ছে..." -ForegroundColor Cyan
git add -A
git status --short
git commit -m $CommitMessage

Write-Host "[5/5] GitHub-এ main ব্রাঞ্চে পুশ করা হচ্ছে..." -ForegroundColor Cyan
git push origin main

Set-Location $SourceDir
Remove-Item -Path $TempDir -Recurse -Force

Write-Host "সফলভাবে LegacyRewriter/Systems-Echo-Structure রিপোজিটরিতে পুশ সম্পন্ন হয়েছে!" -ForegroundColor Green
