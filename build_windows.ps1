$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Для сборки нужен Python 3. После сборки пользователю Python не понадобится."
}

py -3 -m venv .build-venv
& .\.build-venv\Scripts\python.exe -m pip install --upgrade pip pyinstaller
& .\.build-venv\Scripts\python.exe -m unittest -v
& .\.build-venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile --windowed `
    --name "Классификация-книги" book_classification.py

Write-Host ""
Write-Host "Готово: $PSScriptRoot\dist\Классификация-книги.exe" -ForegroundColor Green
