@echo off
rem shadow-nx (2026-12-12): builds tools\dxc_front\dxc_front.cpp as dxc-bin's dxc.exe (see its header).
rem   tools\dxc_front\build.bat
rem Needs dxc-bin\lib\x64\dxcompiler.lib (the import library) and a dxcompiler.dll with the SPIR-V back end in
rem dxc-bin\bin\x64 (docs/shadow-notes.md, section 0: RenderDoc 1.46's plugins\d3d12\dxcompiler.dll, DXC 1.8.2407).
call "%~dp0..\pc_env.bat" >nul || exit /b 1
set "DXCBIN=%~dp0..\..\app\thirdparty\reblue-XenosRecomp\thirdparty\dxc-bin"
"%LLVM_BIN%\clang++.exe" -O2 -std=c++17 -municode -I "%DXCBIN%\inc" "%~dp0dxc_front.cpp" "%DXCBIN%\lib\x64\dxcompiler.lib" -o "%DXCBIN%\bin\x64\dxc.exe" || exit /b 1
echo dxc_front: built %DXCBIN%\bin\x64\dxc.exe
