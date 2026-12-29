# Sources

Every page this project has fetched, and what it was used for. `P` primary/official
carries the design, `S` secondary is context, `L` lead-only is a hint and never proof.

| URL | Type | Title | Retrieved | Used for |
|---|---|---|---|---|
| https://docs.python.org/3.13/library/os.html | P | os — Miscellaneous operating system interfaces — Python 3.13.18 documentation | 2026-12-29 | U-1, U-2: the rendered 3.13 os page: os.remove and os.unlink on a file in use on Windows, and os.replace (atomicity, replacing an existing file) |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/library/os.rst | P | os-rst | 2026-12-29 | U-1, U-2: the source of the 3.13 os page at v3.13.18: os.remove, os.unlink, os.rename and os.replace |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Lib/pathlib/_local.py | P | local-py | 2026-12-29 | U-1: pathlib.Path.unlink at v3.13.18: the os call it makes |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Modules/_io/fileio.c | P | fileio-c | 2026-12-29 | U-1: how _io.FileIO, which open() builds on, opens a file on Windows at v3.13.18 (the C runtime call and its flags) |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Modules/posixmodule.c | P | posixmodule-c | 2026-12-29 | U-1, U-2: os.unlink/os.remove on Windows (DeleteFileW) and os.replace on Windows (MoveFileExW and its flags) at v3.13.18, and the error raised when they fail |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/PC/errmap.h | P | errmap-h | 2026-12-29 | U-1: which errno CPython 3.13.18 gives a Windows error code, ERROR_SHARING_VIOLATION (32) among them |
| https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-deletefilew | P | DeleteFileW function (fileapi.h) - Win32 apps \| Microsoft Learn | 2026-12-29 | U-1: DeleteFileW on a file that has other handles open |
| https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew | P | CreateFileW function (fileapi.h) - Win32 apps \| Microsoft Learn | 2026-12-29 | U-1, U-2: CreateFileW's share modes: FILE_SHARE_DELETE, and the error of an open that conflicts with an open handle's share mode |
| https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499- | P | System Error Codes (0-499) (WinError.h) - Win32 apps \| Microsoft Learn | 2026-12-29 | U-1: system error code 32 (ERROR_SHARING_VIOLATION) and its message |
| https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/open-wopen?view=msvc-180 | P | _open, _wopen \| Microsoft Learn | 2026-12-29 | U-1: the C runtime's _wopen, which FileIO calls on Windows: the sharing it opens with, if the page says |
| https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/sopen-wsopen?view=msvc-180 | P | _sopen, _wsopen \| Microsoft Learn | 2026-12-29 | U-1: the C runtime's sharing flags (_SH_DENYNO and the others): what each permits |
| https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw | P | MoveFileExW function (winbase.h) - Win32 apps \| Microsoft Learn | 2026-12-29 | U-2: MoveFileExW with MOVEFILE_REPLACE_EXISTING: what it does to an existing destination, what it promises about atomicity, and when it fails |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/builtins/exceptions.rst | P | exceptions-rst | 2026-12-29 | U-1: OSError's winerror and errno on Windows, and which errno values PermissionError corresponds to (the rendered 3.13 os page links ../builtins/exceptions.html; Doc/library/exceptions.rst answered HTTP 404 at v3.13.18) |
| https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntifs/ns-ntifs-_file_rename_information | P | FILE_RENAME_INFORMATION (ntifs.h) - Windows drivers \| Microsoft Learn | 2026-12-29 | U-2: the rename that replaces an existing file: whether it may replace a file that has open handles, and the POSIX semantics flag |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/c-api/exceptions.rst | P | exceptions-rst | 2026-12-29 | U-1, U-2: PyErr_SetExcFromWindowsErr and its WithFilenameObject forms, which os.unlink and os.replace call on failure on Windows: where the error code comes from and the OSError they build |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/builtins/functions.rst | P | functions-rst | 2026-12-29 | U-1: open() at v3.13.18: that a binary-mode open returns a buffered object over a raw io.FileIO, and the 'x' mode |
