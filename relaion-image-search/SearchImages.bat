@echo off
cd /d %~dp0

set "word="
set "count="
set "mode="
set /p word=Word to search (Enter = no word):
set /p count=How many images (Enter = 100):
if "%count%"=="" set count=100

echo.
echo Search mode:
echo   1 = caption is ONLY the word
echo   2 = whole word inside a sentence (excludes e.g. smoothie)
echo   3 = any caption containing the text (includes e.g. smoothie)
set /p mode=Choose 1, 2 or 3 (Enter = 2):
if "%mode%"=="" set mode=2

python search_images.py "%word%" %count% %mode%
echo.
pause
