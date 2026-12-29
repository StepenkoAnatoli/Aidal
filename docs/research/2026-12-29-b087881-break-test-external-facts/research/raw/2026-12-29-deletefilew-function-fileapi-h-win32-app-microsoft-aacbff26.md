---
url: https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-deletefilew
retrieved: 2026-12-29
command: http-keyless scrape https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-deletefilew
statusCode: 200
transport: http-keyless
completeness: partial
omitted: 3 sibling section(s) totalling ~68 words were outside the page's main content and are not in this capture
title: DeleteFileW function (fileapi.h) - Win32 apps | Microsoft Learn
---
Documentation index: https://learn.microsoft.com/llms.txt







 Table of contents



 Exit editor mode






































 Ask Learn





 Ask Learn















 Reading mode




 Table of contents


 [Read in English](#)






 Add






 Add to Plans



 [Edit](https://github.com/MicrosoftDocs/sdk-api/blob/docs/sdk-api-src/content/fileapi/nf-fileapi-deletefilew.md)









 Copy Markdown






 Print





















 Note



 Access to this page requires authorization. You can try [signing in](#) or changing directories .



 Access to this page requires authorization. You can try changing directories .











# DeleteFileW function (fileapi.h)










 Feedback















 Summarize this article for me













## In this article


 Deletes an existing file.

 To perform this operation as a transacted operation, use the [DeleteFileTransacted](/en-us/windows/win32/api/winbase/nf-winbase-deletefiletransactedw) function.

## Syntax

 `BOOL DeleteFileW(
 [in] LPCWSTR lpFileName
);
`

## Parameters

 `[in] lpFileName`

 The name of the file to be deleted.

 By default, the name is limited to MAX_PATH characters. To extend this limit to 32,767 wide characters, prepend "\\?\" to the path. For more information, see [Naming Files, Paths, and Namespaces](/en-us/windows/win32/fileio/naming-a-file).


 Tip

 Starting with Windows 10, Version 1607, you can opt-in to remove the MAX_PATH limitation without prepending "\\?\". See the "Maximum Path Length Limitation" section of [Naming Files, Paths, and Namespaces](/en-us/windows/win32/fileio/naming-a-file) for details.

## Return value

 If the function succeeds, the return value is nonzero.

 If the function fails, the return value is zero (0). To get extended error information, call [GetLastError](/en-us/windows/win32/api/errhandlingapi/nf-errhandlingapi-getlasterror).

## Remarks

 If an application attempts to delete a file that does not exist, the **DeleteFile** function fails with **ERROR_FILE_NOT_FOUND**. If the file is a read-only file, the function fails with **ERROR_ACCESS_DENIED**.

 The following list identifies some tips for deleting, removing, or closing files:



- To delete a read-only file, first you must remove the read-only attribute.

- To delete or rename a file, you must have either delete permission on the file, or delete child permission in the parent directory.

- To recursively delete the files in a directory, use the [SHFileOperation](/en-us/windows/win32/api/shellapi/nf-shellapi-shfileoperationw) function.

- To remove an empty directory, use the [RemoveDirectory](nf-fileapi-removedirectoryw) function.

- To close an open file, use the [CloseHandle](/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle) function.

 If you set up a directory with all access except delete and delete child, and the access control lists (ACL) of new files are inherited, then you can create a file without being able to delete it. However, then you can create a file, and then get all the access you request on the handle that is returned to you at the time you create the file.

 If you request delete permission at the time you create a file, you can delete or rename the file with that handle, but not with any other handle. For more information, see [File Security and Access Rights](/en-us/windows/win32/FileIO/file-security-and-access-rights).

 The **DeleteFile** function fails if an application attempts to delete a file that has other handles open for normal I/O or as a memory-mapped file (**FILE_SHARE_DELETE** must have been specified when other handles were opened).

 The **DeleteFile** function marks a file for deletion on close. Therefore, the file deletion does not occur until the last handle to the file is closed. Subsequent calls to [CreateFile](nf-fileapi-createfilew) to open the file fail with **ERROR_ACCESS_DENIED**.

 The use of POSIX delete causes the file to be deleted while handles remain open. Subsequent calls to [CreateFile](nf-fileapi-createfilew) to open the file fail with **ERROR_FILE_NOT_FOUND**.

 Symbolic link behavior:

 If the path points to a symbolic link, the symbolic link is deleted, not the target. To delete a target, you must call [CreateFile](nf-fileapi-createfilew) and specify **FILE_FLAG_DELETE_ON_CLOSE**.

 In Windows 8 and Windows Server 2012, this function is supported by the following technologies:




| Technology | Supported |



| Server Message Block (SMB) 3.0 protocol | Yes |

| SMB 3.0 Transparent Failover (TFO) | Yes |

| SMB 3.0 with Scale-out File Shares (SO) | Yes |

| Cluster Shared Volume File System (CsvFS) | Yes |

| Resilient File System (ReFS) | Yes |

#### Examples

 For an example, see [Locking and Unlocking Byte Ranges in Files](/en-us/windows/win32/FileIO/locking-and-unlocking-byte-ranges-in-files).


 Note

 The `fileapi.h` header defines DeleteFile as an alias that automatically selects the ANSI or Unicode version of this function based on the definition of the UNICODE preprocessor constant. Mixing usage of the encoding-neutral alias with code that is not encoding-neutral can lead to mismatches that result in compilation or runtime errors. For more information, see [Conventions for Function Prototypes](/en-us/windows/win32/intl/conventions-for-function-prototypes).

## Requirements




| Requirement | Value |



| **Minimum supported client** | Windows XP [desktop apps | UWP apps] |

| **Minimum supported server** | Windows Server 2003 [desktop apps | UWP apps] |

| **Target Platform** | Windows |

| **Header** | fileapi.h (include Windows.h) |

| **Library** | Kernel32.lib |

| **DLL** | Kernel32.dll |

## See also

 [CloseHandle](/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle)

 [CreateFile](nf-fileapi-createfilew)

 [DeleteFileTransacted](/en-us/windows/win32/api/winbase/nf-winbase-deletefiletransactedw)

 [File Management Functions](/en-us/windows/win32/FileIO/file-management-functions)

 [Symbolic Links](/en-us/windows/win32/FileIO/symbolic-links)
















## Feedback



 Was this page helpful?







 Yes





 No






 No



 Need help with this topic?



 Want to try using Ask Learn to clarify or guide you through this topic?














 Ask Learn





 Ask Learn







 Suggest a fix?






















## Additional resources















- Last updated on
 2024-01-04
