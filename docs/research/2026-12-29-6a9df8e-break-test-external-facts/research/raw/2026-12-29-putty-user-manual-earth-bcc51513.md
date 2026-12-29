---
url: https://the.earth.li/~sgtatham/putty/0.85/htmldoc/
retrieved: 2026-12-29
command: http-keyless scrape https://the.earth.li/~sgtatham/putty/latest/htmldoc/
statusCode: 200
transport: http-keyless
completeness: full
title: PuTTY User Manual
---
PuTTY User Manual




 Previous | Contents | [Index](IndexPage.html) | [Next](Chapter1.html)

# PuTTY User Manual


PuTTY is a free (MIT-licensed) Windows Telnet and SSH client. This manual documents PuTTY, and its companion utilities PSCP, PSFTP, Plink, Pageant and PuTTYgen.


*Note to Unix users:* this manual currently primarily documents the Windows versions of the PuTTY utilities. Some options are therefore mentioned that are absent from the Unix version; the Unix version has features not described here; and the `pterm` and command-line `puttygen` and `pageant` utilities are not described at all. The only Unix-specific documentation that currently exists is the man pages.


This manual is copyright 1997-2026 Simon Tatham. All rights reserved. You may distribute this documentation under the MIT licence. See [appendix D](AppendixD.html#licence) for the licence text in full.



- [Chapter 1: Introduction to PuTTY](Chapter1.html#intro)

 [1.1 What are SSH, Telnet, Rlogin, and SUPDUP?](Chapter1.html#you-what)

- [1.2 How do SSH, Telnet, Rlogin, and SUPDUP differ?](Chapter1.html#which-one)



- [Chapter 2: Getting started with PuTTY](Chapter2.html#gs)

 [2.1 Starting a session](Chapter2.html#gs-insecure)

- [2.2 Verifying the host key (SSH only)](Chapter2.html#gs-hostkey)

- [2.3 Logging in](Chapter2.html#gs-login)

- [2.4 After logging in](Chapter2.html#gs-session)

- [2.5 Logging out](Chapter2.html#gs-logout)



- [Chapter 3: Using PuTTY](Chapter3.html#using)

 [3.1 During your session](Chapter3.html#using-session)

- [3.2 Creating a log file of your session](Chapter3.html#using-logging)

- [3.3 Altering your character set configuration](Chapter3.html#using-translation)

- [3.4 Using X11 forwarding in SSH](Chapter3.html#using-x-forwarding)

- [3.5 Using port forwarding in SSH](Chapter3.html#using-port-forwarding)

- [3.6 Connecting to a local serial line](Chapter3.html#using-serial)

- [3.7 Making raw TCP connections](Chapter3.html#using-rawprot)

- [3.8 Connecting using the Telnet protocol](Chapter3.html#using-telnet)

- [3.9 Connecting using the Rlogin protocol](Chapter3.html#using-rlogin)

- [3.10 Connecting using the SUPDUP protocol](Chapter3.html#using-supdup)

- [3.11 The PuTTY command line](Chapter3.html#using-cmdline)



- [Chapter 4: Configuring PuTTY](Chapter4.html#config)

 [4.1 The Session panel](Chapter4.html#config-session)

- [4.2 The Logging panel](Chapter4.html#config-logging)

- [4.3 The Terminal panel](Chapter4.html#config-terminal)

- [4.4 The Keyboard panel](Chapter4.html#config-keyboard)

- [4.5 The Bell panel](Chapter4.html#config-bell)

- [4.6 The Features panel](Chapter4.html#config-features)

- [4.7 The Window panel](Chapter4.html#config-window)

- [4.8 The Appearance panel](Chapter4.html#config-appearance)

- [4.9 The Behaviour panel](Chapter4.html#config-behaviour)

- [4.10 The Translation panel](Chapter4.html#config-translation)

- [4.11 The Selection panel](Chapter4.html#config-selection)

- [4.12 The Copy panel](Chapter4.html#config-selection-copy)

- [4.13 The Colours panel](Chapter4.html#config-colours)

- [4.14 The Connection panel](Chapter4.html#config-connection)

- [4.15 The Data panel](Chapter4.html#config-data)

- [4.16 The Proxy panel](Chapter4.html#config-proxy)

- [4.17 The SSH panel](Chapter4.html#config-ssh)

- [4.18 The Kex panel](Chapter4.html#config-ssh-kex)

- [4.19 The Host Keys panel](Chapter4.html#config-ssh-hostkey)

- [4.20 The Cipher panel](Chapter4.html#config-ssh-encryption)

- [4.21 The Auth panel](Chapter4.html#config-ssh-auth)

- [4.22 The Credentials panel](Chapter4.html#config-ssh-auth-creds)

- [4.23 The GSSAPI panel](Chapter4.html#config-ssh-auth-gssapi)

- [4.24 The TTY panel](Chapter4.html#config-ssh-tty)

- [4.25 The X11 panel](Chapter4.html#config-ssh-x11)

- [4.26 The Tunnels panel](Chapter4.html#config-ssh-portfwd)

- [4.27 The Bugs and More Bugs panels](Chapter4.html#config-ssh-bugs)

- [4.28 The ‘Bare ssh-connection’ protocol](Chapter4.html#config-psusan)

- [4.29 The Serial panel](Chapter4.html#config-serial)

- [4.30 The Telnet panel](Chapter4.html#config-telnet)

- [4.31 The Rlogin panel](Chapter4.html#config-rlogin)

- [4.32 The SUPDUP panel](Chapter4.html#config-supdup)

- [4.33 Storing configuration in a file](Chapter4.html#config-file)



- [Chapter 5: Using PSCP to transfer files securely](Chapter5.html#pscp)

 [5.1 Starting PSCP](Chapter5.html#pscp-starting)

- [5.2 PSCP Usage](Chapter5.html#pscp-usage)



- [Chapter 6: Using PSFTP to transfer files securely](Chapter6.html#psftp)

 [6.1 Starting PSFTP](Chapter6.html#psftp-starting)

- [6.2 Running PSFTP](Chapter6.html#psftp-commands)

- [6.3 Using public key authentication with PSFTP](Chapter6.html#psftp-pubkey)



- [Chapter 7: Using the command-line connection tool Plink](Chapter7.html#plink)

 [7.1 Starting Plink](Chapter7.html#plink-starting)

- [7.2 Using Plink](Chapter7.html#plink-usage)

- [7.3 Using Plink in batch files and scripts](Chapter7.html#plink-batch)

- [7.4 Using Plink with Git](Chapter7.html#plink-git)

- [7.5 Using Plink with CVS](Chapter7.html#plink-cvs)

- [7.6 Using Plink with WinCVS](Chapter7.html#plink-wincvs)



- [Chapter 8: Using public keys for SSH authentication](Chapter8.html#pubkey)

 [8.1 Public key authentication - an introduction](Chapter8.html#pubkey-intro)

- [8.2 Using PuTTYgen, the PuTTY key generator](Chapter8.html#pubkey-puttygen)

- [8.3 Getting ready for public key authentication](Chapter8.html#pubkey-gettingready)



- [Chapter 9: Using Pageant for authentication](Chapter9.html#pageant)

 [9.1 Getting started with Pageant](Chapter9.html#pageant-start)

- [9.2 The Pageant main window](Chapter9.html#pageant-mainwin)

- [9.3 The Pageant command line](Chapter9.html#pageant-cmdline)

- [9.4 Using agent forwarding](Chapter9.html#pageant-forward)

- [9.5 Loading keys without decrypting them](Chapter9.html#pageant-deferred-decryption)

- [9.6 Security considerations](Chapter9.html#pageant-security)



- [Chapter 10: Common error messages](Chapter10.html#errors)

 [10.1 ‘The host key is not cached for this server’](Chapter10.html#errors-hostkey-absent)

- [10.2 ‘WARNING - POTENTIAL SECURITY BREACH!’](Chapter10.html#errors-hostkey-wrong)

- [10.3 ‘This server presented a certified host key which was signed by a different certification authority ...’](Chapter10.html#errors-cert-mismatch)

- [10.4 ‘SSH protocol version 2 required by our configuration but remote only provides (old, insecure) SSH-1’](Chapter10.html#errors-ssh-protocol)

- [10.5 ‘The first cipher supported by the server is ... below the configured warning threshold’](Chapter10.html#errors-cipher-warning)

- [10.6 ‘Remote side sent disconnect message type 2 (protocol error): "Too many authentication failures for root"’](Chapter10.html#errors-toomanyauth)

- [10.7 ‘Internal error’, ‘Internal fault’, ‘Assertion failed’](Chapter10.html#errors-internal)

- [10.8 ‘Unable to use key file’, ‘Couldn't load private key’, ‘Couldn't load this key’](Chapter10.html#errors-cant-load-key)

- [10.9 ‘Server refused our key’, ‘Server refused our public key’, ‘Key refused’](Chapter10.html#errors-refused)

- [10.10 ‘Access denied’, ‘Authentication refused’](Chapter10.html#errors-access-denied)

- [10.11 ‘No supported authentication methods available’](Chapter10.html#errors-no-auth)

- [10.12 ‘Incorrect MAC received on packet’ or ‘Incorrect CRC received on packet’](Chapter10.html#errors-crc)

- [10.13 ‘Incoming packet was garbled on decryption’](Chapter10.html#errors-garbled)

- [10.14 ‘PuTTY X11 proxy: various errors’](Chapter10.html#errors-x11-proxy)

- [10.15 ‘Network error: Software caused connection abort’](Chapter10.html#errors-connaborted)

- [10.16 ‘Network error: Connection reset by peer’](Chapter10.html#errors-connreset)

- [10.17 ‘Network error: Connection refused’](Chapter10.html#errors-connrefused)

- [10.18 ‘Network error: Connection timed out’](Chapter10.html#errors-conntimedout)

- [10.19 ‘Network error: Cannot assign requested address’](Chapter10.html#errors-cannotassignaddress)



- [Appendix A: PuTTY FAQ](AppendixA.html#faq)

 [A.1 Introduction](AppendixA.html#faq-intro)

- [A.2 Features supported in PuTTY](AppendixA.html#faq-support)

- [A.3 Ports to other operating systems](AppendixA.html#faq-ports)

- [A.4 Embedding PuTTY in other programs](AppendixA.html#faq-embedding)

- [A.5 Details of PuTTY's operation](AppendixA.html#faq-details)

- [A.6 HOWTO questions](AppendixA.html#faq-howto)

- [A.7 Troubleshooting](AppendixA.html#faq-trouble)

- [A.8 Security questions](AppendixA.html#faq-secure)

- [A.9 Administrative questions](AppendixA.html#faq-admin)

- [A.10 Miscellaneous questions](AppendixA.html#faq-misc)



- [Appendix B: Feedback and bug reporting](AppendixB.html#feedback)

 [B.1 General guidelines](AppendixB.html#feedback-general)

- [B.2 Reporting bugs](AppendixB.html#feedback-bugs)

- [B.3 Reporting security vulnerabilities](AppendixB.html#feedback-vulns)

- [B.4 Requesting extra features](AppendixB.html#feedback-features)

- [B.5 Requesting features that have already been requested](AppendixB.html#feedback-feature-priority)

- [B.6 Contributing to the code](AppendixB.html#feedback-patches)

- [B.7 Workarounds for SSH server bugs](AppendixB.html#feedback-workarounds)

- [B.8 Support requests](AppendixB.html#feedback-support)

- [B.9 Web server administration](AppendixB.html#feedback-webadmin)

- [B.10 Asking permission for things](AppendixB.html#feedback-permission)

- [B.11 Mirroring the PuTTY web site](AppendixB.html#feedback-mirrors)

- [B.12 Praise and compliments](AppendixB.html#feedback-compliments)

- [B.13 E-mail address](AppendixB.html#feedback-address)



- [Appendix C: PPK file format](AppendixC.html#ppk)

 [C.1 Overview](AppendixC.html#ppk-overview)

- [C.2 Outer layer](AppendixC.html#ppk-outer)

- [C.3 Private key encodings](AppendixC.html#ppk-privkeys)

- [C.4 Key derivation](AppendixC.html#ppk-keys)

- [C.5 Older versions of the PPK format](AppendixC.html#ppk-old)



- [Appendix D: PuTTY Licence](AppendixD.html#licence)

- [Appendix E: PuTTY hacking guide](AppendixE.html#udp)

 [E.1 Cross-OS portability](AppendixE.html#udp-portability)

- [E.2 Multiple backends treated equally](AppendixE.html#udp-multi-backend)

- [E.3 Multiple sessions per process on some platforms](AppendixE.html#udp-globals)

- [E.4 C, not C++](AppendixE.html#udp-pure-c)

- [E.5 Security-conscious coding](AppendixE.html#udp-security)

- [E.6 Independence of specific compiler](AppendixE.html#udp-multi-compiler)

- [E.7 Small code size](AppendixE.html#udp-small)

- [E.8 Single-threaded code](AppendixE.html#udp-single-threaded)

- [E.9 Keystrokes sent to the server wherever possible](AppendixE.html#udp-keystrokes)

- [E.10 640×480 friendliness in configuration panels](AppendixE.html#udp-640x480)

- [E.11 Coroutines in protocol code](AppendixE.html#udp-ssh-coroutines)

- [E.12 Explicit vtable structures to implement traits](AppendixE.html#udp-traits)

- [E.13 Do as we say, not as we do](AppendixE.html#udp-perfection)



- [Appendix F: PuTTY download keys and signatures](AppendixF.html#pgpkeys)

 [F.1 Public keys](AppendixF.html#pgpkeys-pubkey)

- [F.2 Security details](AppendixF.html#pgpkeys-security)

- [F.3 Key rollover](AppendixF.html#pgpkeys-rollover)



- [Appendix G: SSH-2 names specified for PuTTY](AppendixG.html#sshnames)

 [G.1 Connection protocol channel request names](AppendixG.html#sshnames-channel)

- [G.2 Key exchange method names](AppendixG.html#sshnames-kex)

- [G.3 Encryption algorithm names](AppendixG.html#sshnames-encrypt)

- [G.4 Agent extension request names](AppendixG.html#sshnames-agent)



- [Appendix H: PuTTY authentication plugin protocol](AppendixH.html#authplugin)

 [H.1 Requirements](AppendixH.html#authplugin-req)

- [H.2 Transport and configuration](AppendixH.html#authplugin-transport)

- [H.3 Data formats and marshalling](AppendixH.html#authplugin-formats)

- [H.4 Protocol versioning](AppendixH.html#authplugin-version)

- [H.5 Overview and sequence of events](AppendixH.html#authplugin-overview)

- [H.6 Message formats](AppendixH.html#authplugin-messages)

- [H.7 References](AppendixH.html#authplugin-refs)



- [Appendix I: PuTTY privacy considerations](AppendixI.html#privacy)

 [I.1 Information that PuTTY stores locally](AppendixI.html#privacy-local)

- [I.2 Sending information over the network](AppendixI.html#privacy-network)

- [I.3 Configuration](AppendixI.html#privacy-config)

- [I.4 Modified versions of PuTTY](AppendixI.html#privacy-modified)



- [Index](IndexPage.html#Index)

 If you want to provide feedback on this manual or on the PuTTY tools themselves, see the [Feedback page](https://www.chiark.greenend.org.uk/~sgtatham/putty/feedback.html).


[PuTTY release 0.85]
