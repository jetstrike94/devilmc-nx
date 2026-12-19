@echo off
rem Sets up the Windows host toolchain for building ReXGlue projects:
rem   - MSVC 14.5x headers/libs + Windows SDK (vcvars64)
rem   - VS-bundled CMake 4.x and Ninja 1.13 (never the MSYS2 cmake: it mangles Windows paths)
rem   - LLVM clang 22 driving the MSVC ABI (-target x86_64-pc-windows-msvc), linked with lld-link
rem Usage: call tools\pc_env.bat, then run cmake with %REX_CMAKE_COMPILERS%.
rem shadow-nx (2026-12-12): this PC has Visual Studio 18 Community (not the Build Tools), its own clang (the "C++ Clang
rem Compiler for Windows" component) and Python 3.11 in the user's AppData. From PowerShell run this file through
rem $env:ComSpec: `cmd` there is devkitPro MSYS2's stub, which runs nothing.
rem devilmc-nx (2026-12-20): VSROOT and PYDIR set before this file runs are kept (tools\make_nro.ps1 finds them).
if not defined VSROOT set "VSROOT=C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools"
if not exist "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" set "VSROOT=C:\Program Files\Microsoft Visual Studio\18\Community"
if exist "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" (
  call "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul || exit /b 1
) else (
  rem an install without vcvars64.bat: VsDevCmd sets the same x64 environment
  call "%VSROOT%\Common7\Tools\VsDevCmd.bat" -arch=amd64 -host_arch=amd64 -no_logo >nul 2>nul || exit /b 1
)
if not exist "%VCToolsInstallDir%lib\x64\msvcrt.lib" (echo pc_env: the MSVC x64 libraries are not installed ^(Desktop development with C++^) & exit /b 1)
set "PATH=%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%"
if not defined PYDIR set "PYDIR=%LOCALAPPDATA%\Programs\Python\Python311"
if not exist "%PYDIR%\python.exe" set "PYDIR=C:\Python314"
set "PATH=%PYDIR%;%PATH%"
set "PYEXE=%PYDIR:\=/%/python.exe"
set "LLVM_BIN=C:/devkitPro/msys2/clang64/bin"
if not exist "%LLVM_BIN%/clang++.exe" set "LLVM_BIN=C:/Program Files/LLVM/bin"
if not exist "%LLVM_BIN%/clang++.exe" set "LLVM_BIN=%VSROOT:\=/%/VC/Tools/Llvm/x64/bin"
if not exist "%LLVM_BIN%/clang++.exe" (echo pc_env: no LLVM clang found ^(the "C++ Clang Compiler for Windows" component^) & exit /b 1)
if not exist "%LLVM_BIN%/lld-link.exe" (echo pc_env: no lld-link in %LLVM_BIN% & exit /b 1)
set REX_CMAKE_COMPILERS="-DCMAKE_C_COMPILER=%LLVM_BIN%/clang.exe" "-DCMAKE_CXX_COMPILER=%LLVM_BIN%/clang++.exe" -DCMAKE_C_COMPILER_TARGET=x86_64-pc-windows-msvc -DCMAKE_CXX_COMPILER_TARGET=x86_64-pc-windows-msvc -DCMAKE_LINKER_TYPE=LLD "-DCMAKE_RC_COMPILER=%LLVM_BIN%/llvm-rc.exe" "-DCMAKE_AR=%LLVM_BIN%/llvm-ar.exe" "-DCMAKE_C_FLAGS=-march=x86-64-v2" "-DCMAKE_CXX_FLAGS=-march=x86-64-v2" "-DPYTHON_EXECUTABLE=%PYEXE%" "-DPython3_EXECUTABLE=%PYEXE%"
rem The code generator writes the loaded game image here (tools\post_codegen.py: ro_constants.py and the entry modes
rem of flush_mode_flow.py read it). Game data: never committed or distributed.
set "REXGLUE_DUMP_IMAGE=%~dp0..\out\renut_image.bin"
