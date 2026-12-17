@echo off
rem shadow-nx (2026-12-12): configures the port's own SDK (sdk\) for the host build (the code generator, rexglue.exe)
rem into out\host; the base pointed at banjo-nx's rexglue-sdk, which this PC does not have.
call "%~dp0pc_env.bat" || exit /b 1
cmake -S "%~dp0..\sdk" -B "%~dp0..\out\host" -G Ninja -DCMAKE_BUILD_TYPE=Release %REX_CMAKE_COMPILERS% -DREXGLUE_ENABLE_TRACY=OFF
