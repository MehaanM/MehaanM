<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/MehaanM/MehaanM/output/header-phone.svg">
    <img src="https://raw.githubusercontent.com/MehaanM/MehaanM/output/header.svg" width="100%" alt="Mehaan Minocha, 13 years old. Cybersecurity, software and embedded systems. Learning how systems work, and how to secure them.">
  </picture>
</p>

<p align="center">
  I'm a <strong>13-year-old student and security&nbsp;researcher</strong>.<br>
  I build security tools and firmware for microcontrollers, and then I try&nbsp;to&nbsp;break&nbsp;them.<br>
  I'm also practicing <strong>advanced hacking in legal environments</strong>, such as isolated labs&nbsp;and&nbsp;CTFs.
</p>

<p align="center">
  <strong>Open to internships, mentorship and collaboration.</strong>
</p>

<p align="center">
  <a href="https://github.com/MehaanM?tab=followers"><img src="https://raw.githubusercontent.com/MehaanM/MehaanM/output/follow.svg" width="290" alt="Follow MehaanM on GitHub"></a>
  <a href="https://github.com/MehaanM/Operation-Phantom32"><img src="https://raw.githubusercontent.com/MehaanM/MehaanM/output/star.svg" width="290" alt="Star Operation Phantom32 on GitHub"></a>
</p>

<p align="center">
  <a href="https://github.com/MehaanM/Operation-Phantom32/discussions"><kbd>&nbsp; Start a conversation &nbsp;</kbd></a>
  <a href="https://github.com/MehaanM?tab=repositories"><kbd>&nbsp; See my repositories &nbsp;</kbd></a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/MehaanM/MehaanM/output/stats-phone.svg">
    <img src="https://raw.githubusercontent.com/MehaanM/MehaanM/output/stats.svg" width="100%" alt="GitHub stats: stars over time, languages, forks, downloads and releases.">
  </picture>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/MehaanM/MehaanM/output/contribution-flyover.svg" width="100%" alt="A stealth aircraft sweeps my contribution calendar at night. Every active day rises as a tower as tall as its contribution count.">
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/MehaanM/MehaanM/output/keyboard-phone.svg">
    <img src="https://raw.githubusercontent.com/MehaanM/MehaanM/output/keyboard.svg" width="100%" alt="Tech stack: C, C++, Python, Java, JavaScript, HTML, CSS, ESP32, Arduino, PlatformIO, Kali Linux, Git, GitHub and VS Code.">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/MehaanM/Operation-Phantom32">
    <picture>
      <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/MehaanM/MehaanM/output/board-phone.svg">
      <img src="https://raw.githubusercontent.com/MehaanM/MehaanM/output/board.svg" width="100%" alt="Featured project: Operation Phantom32, security research firmware for the ESP32 with its own web dashboard.">
    </picture>
  </a>
</p>

[Operation Phantom32](https://github.com/MehaanM/Operation-Phantom32) turns an inexpensive ESP32 board into a wireless security lab. It has more than 80 tools for Wi-Fi and Bluetooth research, and you control them from a web page that the board hosts itself. The firmware builds for 16 boards, is checked by over 2,200 automated tests, and can be installed straight from a browser.

<p align="center">
  <a href="https://github.com/MehaanM/Operation-Phantom32"><kbd>&nbsp; Source code &nbsp;</kbd></a>
  <a href="https://mehaanm.github.io/Operation-Phantom32/"><kbd>&nbsp; Install it &nbsp;</kbd></a>
  <a href="https://github.com/MehaanM/Operation-Phantom32/tree/main/docs"><kbd>&nbsp; Documentation &nbsp;</kbd></a>
  <a href="https://www.youtube.com/watch?v=75shu5DCqmM"><kbd>&nbsp; Watch the demo &nbsp;</kbd></a>
</p>

### Build it. Break it. Fix what broke.

Once something works, I go back and attack it. I have finished 13 security reviews of my own firmware so far. These are three of the problems they turned up:

- **The rate limiter gave up under pressure.** When it was too busy to check a request, it let the request through. Now it refuses. [See&nbsp;the&nbsp;fix](https://github.com/MehaanM/Operation-Phantom32/commit/94a083e)
- **The backup could not be restored.** Password changes are backed up in case the power is cut, but the copy lost the end of the password hash, so restoring it would have locked the owner out. [See&nbsp;the&nbsp;fix](https://github.com/MehaanM/Operation-Phantom32/commit/c5fe439)
- **The rollback had nowhere to go.** A bad update was meant to fall back to the previous version, but the flash layout only had room for one. [See&nbsp;the&nbsp;fix](https://github.com/MehaanM/Operation-Phantom32/commit/9dedf87)

### What I'm exploring

- Wi-Fi protocol analysis, especially management frames and WPA handshakes
- Embedded hardening: secure boot, encrypted storage and signed firmware
- Support for more ESP32 boards
- Contributing to open-source security tools

### Ground rules

All of my research runs on hardware I own, in isolated labs, or in CTF environments. I do not support or practice unauthorized access.

<p align="center">
  <sub>Every picture here is drawn by <a href="https://github.com/MehaanM/MehaanM/tree/main/scripts">a Python script</a>, and the numbers are updated four times a day.</sub>
</p>
