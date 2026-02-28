@echo off
setlocal

python -m pip install --upgrade pip
pip install -r requirements.txt

pyinstaller --noconfirm --windowed --onefile --name "AIBlogAutoWriter" app.py

echo.
echo Build complete. Executable: dist\AIBlogAutoWriter.exe
pause
