# CodexBD-URLchecker

A Python CLI tool for scanning URLs for phishing indicators, risky schemes, redirect chains, SSL/TLS certificates, domain age (WHOIS), and web/browser permission/access patterns (camera, mic, geolocation, clipboard, WebRTC, storage, etc.).

## Features
- Phishing & malicious link heuristics (raw IPs, `@` spoofing, punycode, shorteners, risky TLDs, lure keywords, executable payloads, obfuscated JS)
- Camera, microphone, geolocation, clipboard, notification, WebRTC/screen, sensor & storage/file access probe
- Redirect chain tracing, SSL certificate check & WHOIS domain age lookup
- Interactive terminal UI with risk score meter

## Installation

```bash
git clone [https://github.com/codex1971/CodexBD-URLchecker.git](https://github.com/codex1971/CodexBD-URLchecker.git)
cd CodexBD-URLchecker
pip install -r requirements.txt
python CodexBD-URLchecker.py
