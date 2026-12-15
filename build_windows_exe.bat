@echo off
REM Run this on a Windows PC with Python installed. It makes dist\group1_matrices.exe
pip install pyinstaller numpy
pyinstaller --onefile --windowed --name group1_matrices group1_matrices.py
echo Done. Your program is in the dist folder.
pause
