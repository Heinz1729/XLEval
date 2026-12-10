@echo off
setlocal
set "XLEVAL_PY=C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%XLEVAL_PY%" (
    "%XLEVAL_PY%" -X utf8 -B "%~dp0grade_six.py" --public %*
) else (
    python -X utf8 -B "%~dp0grade_six.py" --public %*
)
exit /b %errorlevel%

