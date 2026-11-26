$ErrorActionPreference = 'Stop'
if (-not (Test-Path '.venv')) { py -m venv .venv }
. .\.venv\Scripts\Activate.ps1
pip install requests
python simulator/simulator.py
