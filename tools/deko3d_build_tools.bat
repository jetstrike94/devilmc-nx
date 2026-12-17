@echo off
rem shadow-nx (2026-12-12): the deko3d PC tools without devkitPro's MSYS2 clang (tools/deko3d_build_tools.sh needs its
rem clang64 packages): uam (app/thirdparty/uam) with Visual Studio's own clang, MSVC target. The uam sources take that
rem target since shadow-nx: a lock word for Mesa's two mutexes (c11/threads.h), NOMINMAX, strtok_s, getopt_long
rem (source/win_getopt.h). SPIRV-Cross: the one RenderDoc ships (plugins\spirv), copied, when there is no SPIRV-Cross
rem source to build (deko3d_build_tools.sh's first argument).
rem   tools\deko3d_build_tools.bat [RenderDoc folder]
setlocal
set "ROOT=%~dp0.."
set "OUT=%ROOT%\out\deko3d_tools"
set "RDOC=%~1"
if "%RDOC%"=="" set "RDOC=D:\tools\RenderDoc_1.46_64"
call "%ROOT%\tools\pc_env.bat" || exit /b 1
if not exist "%OUT%\spirv-cross-build" mkdir "%OUT%\spirv-cross-build"
if not exist "%OUT%\spirv-cross-build\spirv-cross.exe" copy /y "%RDOC%\plugins\spirv\spirv-cross.exe" "%OUT%\spirv-cross-build\" >nul || exit /b 1
cmake -S "%ROOT%\app\thirdparty\uam" -B "%OUT%\uam-build" -G Ninja -DCMAKE_BUILD_TYPE=Release "-DCMAKE_C_COMPILER=%LLVM_BIN%/clang.exe" "-DCMAKE_CXX_COMPILER=%LLVM_BIN%/clang++.exe" || exit /b 1
ninja -C "%OUT%\uam-build" uam_tool || exit /b 1
"%OUT%\uam-build\uam.exe" --version
"%OUT%\spirv-cross-build\spirv-cross.exe" --revision
