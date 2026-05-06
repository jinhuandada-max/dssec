@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --onefile --windowed --name SeedVR-GUI seedvr_gui.py
if errorlevel 1 (
  echo Build failed.
  exit /b 1
)
echo.
echo Done: dist\SeedVR-GUI.exe
echo Copy this exe to a workstation that has Git, Conda/Python, CUDA/PyTorch and the SeedVR runtime available.
