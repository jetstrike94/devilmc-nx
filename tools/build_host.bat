@echo off
rem shadow-nx (2026-12-12): builds a target of the host tree tools\cfg_host.bat configured (out\host), e.g. rexglue.
call "%~dp0pc_env.bat" || exit /b 1
cmake --build "%~dp0..\out\host" --target %1 -j 14
