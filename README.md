<p align="center">
  <img src="./assets/profile-banner.jpg" alt="Mehaan Minocha — Security Researcher & Embedded Systems Engineer" width="100%" />
</p>

<h1 align="center">Mehaan Minocha</h1>

<p align="center">
  <strong>13-year-old security researcher who shipped a 200K-line embedded firmware from scratch.</strong><br/>
  Pentester · Firmware Engineer · Open Source Builder
</p>

<p align="center">
  <a href="https://github.com/MehaanM/Operation-Phantom32"><img src="https://img.shields.io/badge/Featured-Operation%20Phantom32-2563eb?style=for-the-badge&logo=espressif&logoColor=white" alt="Featured project" /></a>
  <a href="https://mehaanm.github.io/Operation-Phantom32/"><img src="https://img.shields.io/badge/Live-Web%20Flasher-00b894?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Web flasher" /></a>
</p>

---

## The short version

I'm a student in Virginia who builds security tools and firmware for microcontrollers. My main project, **Operation Phantom32**, is an ESP32 wireless security research toolkit that I designed, wrote, tested, and maintain solo. It has its own web dashboard, browser-based flasher, transactional crash recovery, and a CI pipeline that builds for 13 different boards on every push.

I don't just write code — I run structured security reviews against my own work and fix every finding, because shipping something you haven't tried to break isn't shipping.

---

## Operation Phantom32 — by the numbers

<table>
  <tr>
    <td align="center"><h2>200K+</h2><sub>Lines of C/C++</sub></td>
    <td align="center"><h2>2,139</h2><sub>Automated tests</sub></td>
    <td align="center"><h2>13</h2><sub>Board targets in CI</sub></td>
    <td align="center"><h2>164</h2><sub>Commits</sub></td>
  </tr>
</table>

<p>
  <a href="https://github.com/MehaanM/Operation-Phantom32/actions/workflows/build.yml"><img src="https://img.shields.io/github/actions/workflow/status/MehaanM/Operation-Phantom32/build.yml?branch=main&style=flat-square&label=CI" alt="CI status" /></a>
  <a href="https://github.com/MehaanM/Operation-Phantom32"><img src="https://img.shields.io/github/stars/MehaanM/Operation-Phantom32?style=flat-square&color=f1c40f" alt="Stars" /></a>
  <a href="https://github.com/MehaanM/Operation-Phantom32"><img src="https://img.shields.io/github/repo-size/MehaanM/Operation-Phantom32?style=flat-square" alt="Repo size" /></a>
  <a href="https://github.com/MehaanM/Operation-Phantom32/blob/main/LICENSE"><img src="https://img.shields.io/github/license/MehaanM/Operation-Phantom32?style=flat-square&color=blueviolet" alt="License" /></a>
</p>

<p align="center">
  <a href="https://github.com/MehaanM/Operation-Phantom32">
    <img src="./assets/operation-phantom32-card.png" alt="Operation Phantom32" width="100%" />
  </a>
</p>

**What's in it:**

- **Wireless security modules** — Wi-Fi scanning, beacon analysis, probe request monitoring, BLE reconnaissance, SSID fuzzing, evil twin detection, and more
- **On-device web dashboard** — Full admin UI served directly from the ESP32, with authentication, session management, CSRF protection, and per-route rate limiting
- **Browser flasher** — Flash firmware from any browser over USB, no drivers or toolchain required
- **Crash recovery** — Transactional NVS writes with brownout detection and automatic rollback, so credentials survive power loss
- **Real CI pipeline** — 13-board build matrix, 2,139 unit tests, AddressSanitizer + UBSan, branch coverage gates, cppcheck static analysis, dependency scanning, and SBOM generation
- **5 completed security reviews** — Structured audits covering auth bypass, resource exhaustion, fail-open logic, JSON injection, credential truncation, and more — every actionable finding fixed

> **[View the source](https://github.com/MehaanM/Operation-Phantom32)** · **[Read the docs](https://github.com/MehaanM/Operation-Phantom32/tree/main/docs)** · **[Try the web flasher](https://mehaanm.github.io/Operation-Phantom32/)**

---

## What I work with

<table>
  <tr>
    <td valign="top"><strong>Languages</strong></td>
    <td>
      <img src="https://img.shields.io/badge/C-A8B9CC?style=flat-square&logo=c&logoColor=111" alt="C" />
      <img src="https://img.shields.io/badge/C++-00599C?style=flat-square&logo=cplusplus&logoColor=fff" alt="C++" />
      <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=fff" alt="Python" />
      <img src="https://img.shields.io/badge/Java-ED8B00?style=flat-square&logo=openjdk&logoColor=fff" alt="Java" />
      <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=111" alt="JavaScript" />
      <img src="https://img.shields.io/badge/HTML-E34F26?style=flat-square&logo=html5&logoColor=fff" alt="HTML" />
      <img src="https://img.shields.io/badge/CSS-1572B6?style=flat-square&logo=css3&logoColor=fff" alt="CSS" />
    </td>
  </tr>
  <tr>
    <td valign="top"><strong>Security</strong></td>
    <td>
      <img src="https://img.shields.io/badge/Kali%20Linux-557C94?style=flat-square&logo=kalilinux&logoColor=fff" alt="Kali Linux" />
      <img src="https://img.shields.io/badge/Pentesting-111?style=flat-square&logo=hackthebox&logoColor=9fef00" alt="Pentesting" />
      <img src="https://img.shields.io/badge/Wireless%20Security-0078D4?style=flat-square&logo=wifi&logoColor=fff" alt="Wireless security" />
      <img src="https://img.shields.io/badge/Threat%20Modeling-dc2626?style=flat-square" alt="Threat modeling" />
    </td>
  </tr>
  <tr>
    <td valign="top"><strong>Embedded</strong></td>
    <td>
      <img src="https://img.shields.io/badge/ESP32-E7352C?style=flat-square&logo=espressif&logoColor=fff" alt="ESP32" />
      <img src="https://img.shields.io/badge/PlatformIO-F5822A?style=flat-square&logo=platformio&logoColor=fff" alt="PlatformIO" />
      <img src="https://img.shields.io/badge/Arduino-00979D?style=flat-square&logo=arduino&logoColor=fff" alt="Arduino" />
    </td>
  </tr>
  <tr>
    <td valign="top"><strong>Tools</strong></td>
    <td>
      <img src="https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=fff" alt="Git" />
      <img src="https://img.shields.io/badge/GitHub%20Actions-2088FF?style=flat-square&logo=githubactions&logoColor=fff" alt="GitHub Actions" />
      <img src="https://img.shields.io/badge/Linux-FCC624?style=flat-square&logo=linux&logoColor=111" alt="Linux" />
      <img src="https://img.shields.io/badge/VS%20Code-007ACC?style=flat-square&logo=visualstudiocode&logoColor=fff" alt="VS Code" />
    </td>
  </tr>
</table>

---

## How I think about security

I approach security the way a pentester should: build it, then break it, then fix what broke.

Every module I write gets authentication checks, input validation, and rate limiting from the start. Then I run adversarial reviews — looking for resource exhaustion, fail-open logic, injection vectors, credential handling mistakes, and crash-recovery edge cases. I've completed **five full security audits** against my own codebase and fixed every actionable finding.

I believe security skills carry a responsibility. All my research runs on **hardware I own, in isolated labs, or in CTF environments**. I do not support or practice unauthorized access.

---

## Currently exploring

- Advanced wireless protocol analysis (802.11 management frames, WPA handshake mechanics)
- Embedded systems security hardening (secure boot, NVS encryption, firmware signing)
- Building out more ESP32 board support and hardware abstraction
- Contributing to open-source security tooling

---

<p align="center">
  <a href="https://github.com/MehaanM"><img src="https://img.shields.io/badge/Follow-MehaanM-181717?style=for-the-badge&logo=github&logoColor=white" alt="Follow" /></a>
  <a href="https://github.com/MehaanM/Operation-Phantom32"><img src="https://img.shields.io/badge/Star-Phantom32-f1c40f?style=for-the-badge&logo=github&logoColor=111" alt="Star" /></a>
</p>

<p align="center"><sub>Ashburn, Virginia · Open to internships, mentorship, and collaboration</sub></p>
