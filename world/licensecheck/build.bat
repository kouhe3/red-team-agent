@echo off
setlocal
if not exist build mkdir build
cl /nologo /W4 /O2 /LD /DUNICODE /D_UNICODE ^
   /Fe:build\nimbus_lic.dll ^
   src\license_checker.c src\license_checker.def ^
   bcrypt.lib
endlocal