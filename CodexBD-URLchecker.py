import os
import re
import sys
import ssl
import time
import shutil
import socket
import textwrap
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from urllib.parse import urlparse, unquote
from colorama import Fore, Style, init

try:
    import whois
except Exception:
    whois = None

init(autoreset=True)

CODEX_ASCII_LOGO = r"""
  ██████╗ ██████╗ ██████╗ ███████╗██╗  ██╗    ██████╗ ██████╗ 
 ██╔════╝██╔═══██╗██╔══██╗██╔════╝╚██╗██╔╝    ██╔══██╗██╔══██╗
 ██║     ██║   ██║██║  ██║█████╗   ╚███╔╝     ██████╔╝██║  ██║
 ██║     ██║   ██║██║  ██║██╔══╝   ██╔██╗     ██╔══██╗██║  ██║
 ╚██████╗╚██████╔╝██████╔╝███████╗██╔╝╚██╗    ██████╔╝██████╔╝
  ╚═════╝ ╚═════╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝    ╚═════╝ ╚═════╝ 
"""

def term_width(default=56, min_w=42, max_w=78):
    try:
        cols = shutil.get_terminal_size(fallback=(default, 24)).columns
    except Exception:
        cols = default
    return max(min_w, min(cols - 2, max_w))

def box_top(w, color=Fore.MAGENTA):
    return f"{color}{Style.BRIGHT}╔{'═' * (w - 2)}╗"

def box_mid(w, color=Fore.MAGENTA):
    return f"{color}{Style.BRIGHT}╠{'═' * (w - 2)}╣"

def box_bot(w, color=Fore.MAGENTA):
    return f"{color}{Style.BRIGHT}╚{'═' * (w - 2)}╝"

def box_line(text, w, border_color=Fore.MAGENTA, text_color=Fore.WHITE, bright=False, indent=1):
    inner = max(w - 4, 20)
    prefix = " " * indent
    avail = max(inner - len(prefix), 10)
    wrapped = textwrap.wrap(text, width=avail) or [""]
    lines = []
    style = Style.BRIGHT if bright else ""
    for chunk in wrapped:
        padded = f"{prefix}{chunk}".ljust(inner)
        lines.append(
            f"{border_color}{Style.BRIGHT}  ║"
            f"{text_color}{style}{padded}"
            f"{border_color}{Style.BRIGHT}  ║"
        )
    return "\n".join(lines)

def clear_screen():
    os.system("clear" if os.name == "posix" else "cls")

def type_print(text, delay=0.004, color=Fore.WHITE):
    for ch in text:
        sys.stdout.write(color + ch)
        sys.stdout.flush()
        time.sleep(delay)
    print(Style.RESET_ALL)

def pulse_scanner(title="SCANNING TARGET", duration=1.2):
    w = term_width()
    radar_frames = [
        ("◉○○○○○○", "LOCKING TARGET"),
        ("◎◉○○○○○", "TRACING ROUTES"),
        ("○◎◉○○○○", "PROBING ACCESS"),
        ("○○◎◉○○○", "SSL & WHOIS"),
        ("○○○◎◉○○", "HEURISTICS"),
        ("○○○○◎◉○", "RISK SCORING"),
        ("○○○○○◎◉", "REPORT READY"),
    ]
    end_time = time.time() + duration
    idx = 0
    while time.time() < end_time:
        bar, stage = radar_frames[idx % len(radar_frames)]
        pulse = "*" if idx % 2 == 0 else "+"
        line = f"  [{pulse}] {title[:18]} [{bar}] {stage}"[:w]
        sys.stdout.write(f"\r{Fore.CYAN}{Style.BRIGHT}{line.ljust(w)}")
        sys.stdout.flush()
        time.sleep(0.11)
        idx += 1
    done = f"  [✓] {title[:18]} [●●●●●●●] DONE"[:w]
    sys.stdout.write(f"\r{Fore.GREEN}{Style.BRIGHT}{done.ljust(w)}\n")
    sys.stdout.flush()

def detection_animation(signals):
    w = term_width()
    if not signals:
        sys.stdout.write(f"  {Fore.GREEN}{Style.BRIGHT}[✓] NO THREAT OR ACCESS SIGNALS LOCKED.\n\n")
        return

    print(f"\n  {Fore.MAGENTA}{Style.BRIGHT}>>> LIVE DETECTION STREAM <<<")
    anim_icons = ["⚡", "◈", "◎", "❖", "✦"]
    for i, (sev, category, detail) in enumerate(signals):
        icon = anim_icons[i % len(anim_icons)]
        if sev == "CRITICAL":
            col = Fore.RED + Style.BRIGHT
        elif sev == "HIGH":
            col = Fore.RED
        elif sev == "MED":
            col = Fore.YELLOW + Style.BRIGHT
        else:
            col = Fore.CYAN

        for step in range(3):
            sweep = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"][(i + step) % 10]
            msg = f"    {sweep} {icon} [{category}]..."[:w]
            sys.stdout.write(f"\r{col}{msg.ljust(w)}")
            sys.stdout.flush()
            time.sleep(0.06)

        final_msg = f"    [{sev}] {icon} {category}: {detail}"
        wrapped = textwrap.wrap(final_msg, width=max(w - 2, 28))
        sys.stdout.write("\r" + " " * w + "\r")
        for idx_l, ln in enumerate(wrapped):
            if idx_l == 0:
                print(f"{col}{ln}")
            else:
                print(f"{Fore.WHITE}      {ln}")
        time.sleep(0.06)
    print("")

def risk_meter(score):
    blocks = int(score / 5)
    pad = 20 - blocks
    if score >= 70:
        c = Fore.RED + Style.BRIGHT
    elif score >= 35:
        c = Fore.YELLOW + Style.BRIGHT
    else:
        c = Fore.GREEN + Style.BRIGHT
    gauge = c + "█" * blocks + Fore.WHITE + Style.DIM + "░" * pad + Style.RESET_ALL
    return f"[{gauge}] {c}{score}%"

def banner():
    clear_screen()
    w = term_width()
    print(Fore.CYAN + Style.BRIGHT + CODEX_ASCII_LOGO)
    print(box_top(w, Fore.MAGENTA))
    print(box_line("CODEX BD // PHISHING & ACCESS RECON", w, Fore.MAGENTA, Fore.WHITE, True))
    print(box_line("Dev: Khokon Talukdar | codexbd", w, Fore.MAGENTA, Fore.CYAN, False))
    print(box_mid(w, Fore.MAGENTA))
    print(box_line("WHAT THIS TOOL DOES (CAPABILITIES):", w, Fore.MAGENTA, Fore.YELLOW, True))
    print(box_line("1. Phishing & Malicious Links: Detects raw IPs, '@' spoofing, homoglyphs, risky schemes & lures.", w, Fore.MAGENTA, Fore.WHITE, False))
    print(box_line("2. Camera & Mic Access Probe: Scans getUserMedia, capture tags, MediaRecorder, WebAudio & policies.", w, Fore.MAGENTA, Fore.WHITE, False))
    print(box_line("3. Any Access Detector: Checks Geolocation, Clipboard, Notifications, Files/Storage, WebRTC/Screen, Sensors & Headers.", w, Fore.MAGENTA, Fore.WHITE, False))
    print(box_line("4. Network, SSL & WHOIS: Traces redirects, verifies HTTPS/SSL certificates & checks domain age.", w, Fore.MAGENTA, Fore.WHITE, False))
    print(box_bot(w, Fore.MAGENTA))
    print("")

def fetch_page(url):
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 14; Mobile) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Mobile Safari/537.36"
        )
    }
    try:
        res = requests.get(url, headers=headers, allow_redirects=True, timeout=12)
        history_chain = [r.url for r in res.history] + [res.url]
        return res.url, res.text, dict(res.headers), history_chain, res.status_code
    except Exception as exc:
        return url, "", {}, [url], str(exc)

def inspect_ssl(domain):
    try:
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(socket.socket(), server_hostname=domain) as sock:
            sock.settimeout(5)
            sock.connect((domain, 443))
            cert = sock.getpeercert()
            return True, cert
    except Exception:
        return False, None

def fetch_domain_age(domain):
    if whois is None:
        return None
    try:
        data = whois.whois(domain)
        created = data.creation_date
        if isinstance(created, list):
            created = created[0]
        if created:
            return max((datetime.now() - created).days, 0)
    except Exception:
        return None
    return None

def detect_all_permissions_and_access(html_text, headers, url_text):
    findings = {
        "camera": False,
        "microphone": False,
        "location": False,
        "clipboard": False,
        "notifications": False,
        "screen_webrtc": False,
        "sensors_device": False,
        "file_contacts": False,
    }
    details = []
    perm_policy = ""

    combined_source = f"{html_text}\n{unquote(url_text)}"

    rules = [
        ("camera", "CAMERA ACCESS", "HIGH", r"getusermedia\s*\(\s*\{[^}]*video\s*:", "getUserMedia({ video }) stream request"),
        ("camera", "CAMERA ACCESS", "HIGH", r"<input[^>]+type\s*=\s*['\"]?file['\"]?[^>]*capture\s*=\s*['\"]?(camera|user|environment)['\"]?", "HTML file input camera capture"),
        ("camera", "CAMERA ACCESS", "MED", r"\b(webcam|camera|selfie|face\s*scan|snapshot)\b", "Camera/selfie reference in page/URL"),

        ("microphone", "MIC ACCESS", "HIGH", r"getusermedia\s*\(\s*\{[^}]*audio\s*:", "getUserMedia({ audio }) stream request"),
        ("microphone", "MIC ACCESS", "HIGH", r"\bmediarecorder\b|\bcreateMediaStreamSource\b|\baudiocontext\b|\bwebkitAudioContext\b", "MediaRecorder / WebAudio stream access"),
        ("microphone", "MIC ACCESS", "MED", r"<input[^>]+type\s*=\s*['\"]?file['\"]?[^>]*capture\s*=\s*['\"]?microphone['\"]?", "HTML file input microphone capture"),

        ("location", "LOCATION ACCESS", "HIGH", r"navigator\.geolocation\.(getCurrentPosition|watchPosition|clearWatch)", "Geolocation GPS/network position request"),
        ("location", "LOCATION ACCESS", "MED", r"\b(geolocation|gps|current\s*location|live\s*location)\b", "Location tracking reference"),

        ("clipboard", "CLIPBOARD ACCESS", "HIGH", r"navigator\.clipboard\.(readText|read|writeText|write)|\bdocument\.execCommand\s*\(\s*['\"]?(copy|paste)['\"]?\s*\)", "Clipboard read/write operation"),

        ("notifications", "NOTIFICATION ACCESS", "MED", r"\bNotification\.requestPermission\b|\bpushManager\.subscribe\b", "Push/Notification permission request"),

        ("screen_webrtc", "SCREEN / WEBRTC ACCESS", "HIGH", r"\b(getDisplayMedia|RTCPeerConnection|createDataChannel)\b", "Screen capture or WebRTC peer connection"),

        ("sensors_device", "DEVICE / SENSOR ACCESS", "MED", r"\b(DeviceMotionEvent|DeviceOrientationEvent|navigator\.(usb|bluetooth|serial|hid|wakeLock|vibrate|getBattery))\b", "Device motion, battery, USB, Bluetooth or hardware API"),

        ("file_contacts", "FILE / STORAGE / CONTACTS ACCESS", "HIGH", r"\b(showOpenFilePicker|showSaveFilePicker|showDirectoryPicker|navigator\.contacts|webkitRequestFileSystem)\b|\b(localStorage|sessionStorage|indexedDB|document\.cookie)\b", "Storage, cookies, contacts or file system access"),
    ]

    for key, cat, sev, pattern, label in rules:
        if re.search(pattern, combined_source, re.IGNORECASE | re.DOTALL):
            findings[key] = True
            details.append((sev, cat, label))

    try:
        soup = BeautifulSoup(html_text, "html.parser")
        for iframe in soup.find_all("iframe"):
            allow_attr = (iframe.get("allow") or "").lower().strip()
            if allow_attr:
                details.append(("HIGH", "IFRAME PERMISSION", f"iframe allow='{allow_attr}'"))
                if "camera" in allow_attr:
                    findings["camera"] = True
                if "microphone" in allow_attr:
                    findings["microphone"] = True
                if "geolocation" in allow_attr:
                    findings["location"] = True
                if "clipboard" in allow_attr:
                    findings["clipboard"] = True
                if "display-capture" in allow_attr:
                    findings["screen_webrtc"] = True

        for form in soup.find_all("form"):
            action_attr = (form.get("action") or "").strip()
            if action_attr.startswith("http://") or action_attr.startswith("//"):
                details.append(("HIGH", "FORM EXFILTRATION", f"Form submits to external/insecure action: {action_attr[:60]}"))
    except Exception:
        pass

    for k, v in headers.items():
        if k.lower() in ("permissions-policy", "feature-policy"):
            perm_policy = v
            details.append(("LOW", "PERMISSION POLICY HEADER", f"{k}: {v[:70]}"))

    seen = set()
    unique_details = []
    for item in details:
        if item not in seen:
            seen.add(item)
            unique_details.append(item)

    return findings, unique_details, perm_policy

def detect_phishing_and_malicious_link(raw_url, final_url, history_chain, html_text, ssl_ok, domain_age, is_ip):
    score = 0
    threats = []

    lower_raw = raw_url.strip().lower()
    lower_final = final_url.lower()
    parsed = urlparse(final_url)
    host = (parsed.netloc.split(":")[0] or "").lower()
    path_query = f"{parsed.path}?{parsed.query}".lower()

    dangerous_schemes = ("javascript:", "data:", "vbscript:", "file:", "blob:")
    if lower_raw.startswith(dangerous_schemes) or lower_final.startswith(dangerous_schemes):
        score += 55
        threats.append(("CRITICAL", "MALICIOUS SCHEME", f"Dangerous URI scheme detected in '{raw_url[:50]}'"))

    if len(history_chain) > 1:
        hops = len(history_chain) - 1
        pts = min(hops * 12, 25)
        score += pts
        threats.append(("MED", "REDIRECT CHAIN", f"URL redirected across {hops} hop(s) to '{final_url[:55]}'"))

    if is_ip:
        score += 35
        threats.append(("HIGH", "RAW IP HOST", f"Direct IPv4 address used instead of domain: {host}"))

    if "@" in final_url:
        score += 35
        threats.append(("HIGH", "URL SPOOFING ('@')", "'@' symbol found in URL, often used to mask true destination"))

    if "xn--" in host:
        score += 30
        threats.append(("HIGH", "PUNYCODE / HOMOGLYPH", f"Internationalized/Punycode domain detected: {host}"))

    sub_levels = max(host.count(".") - 1, 0)
    if sub_levels >= 3:
        score += 20
        threats.append(("MED", "DEEP SUBDOMAIN", f"Excessive subdomain depth detected ({sub_levels} levels)"))

    if host.count("-") >= 3:
        score += 15
        threats.append(("MED", "HYPHENATED DOMAIN", f"Multiple hyphens in host name: {host}"))

    shorteners = {
        "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
        "cutt.ly", "rb.gy", "shorturl.at", "tiny.one", "clck.ru", "s.id"
    }
    if host in shorteners:
        score += 20
        threats.append(("MED", "URL SHORTENER", f"Link shortener hides final destination: {host}"))

    risky_tlds = (".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".click", ".zip", ".mov", ".rest", ".icu")
    if any(host.endswith(tld) for tld in risky_tlds):
        score += 18
        threats.append(("MED", "HIGH-RISK TLD", f"Domain uses frequently abused TLD: {host}"))

    phish_keywords = [
        "login", "signin", "verify", "verification", "update", "secure", "security",
        "account", "wallet", "banking", "password", "reset", "confirm", "suspend",
        "free", "bonus", "gift", "reward", "claim", "airdrop", "win", "offer",
        "bkash", "nagad", "rocket", "upay", "nid", "passport", "kyc",
        "camera", "webcam", "microphone", "mic", "permission", "allow", "spy"
    ]
    matched_words = [w for w in phish_keywords if re.search(rf"\b{re.escape(w)}\b", f"{host} {path_query}")]
    if matched_words:
        pts = min(len(matched_words) * 8, 30)
        score += pts
        threats.append(("HIGH" if len(matched_words) >= 2 else "MED", "PHISHING LURE KEYWORDS", f"Matched keywords: {', '.join(matched_words[:6])}"))

    mal_exts = (".apk", ".exe", ".bat", ".cmd", ".scr", ".ps1", ".vbs", ".jar", ".msi", ".dmg", ".iso", ".sh")
    if any(parsed.path.lower().endswith(ext) for ext in mal_exts):
        score += 35
        threats.append(("CRITICAL", "EXECUTABLE PAYLOAD", f"Direct downloadable executable/script link: {parsed.path}"))

    lower_html = html_text.lower()
    if re.search(r"<input[^>]+type\s*=\s*['\"]?password['\"]?", lower_html):
        score += 15
        threats.append(("MED", "PASSWORD FIELD", "Password input form detected on target page"))

    if re.search(r"(eval\s*\(|atob\s*\(|fromcharcode|unescape\s*\()", lower_html):
        score += 20
        threats.append(("HIGH", "OBFUSCATED SCRIPT", "Obfuscated JavaScript pattern (eval/atob/fromCharCode) detected"))

    if not ssl_ok:
        score += 25
        threats.append(("HIGH", "NO HTTPS / SSL", "Valid SSL/TLS certificate not detected on port 443"))

    if not is_ip:
        if domain_age is not None:
            if domain_age < 30:
                score += 30
                threats.append(("HIGH", "NEW DOMAIN", f"Newly registered domain ({domain_age} days old)"))
            elif domain_age < 180:
                score += 12
                threats.append(("LOW", "YOUNG DOMAIN", f"Domain age is {domain_age} days"))
        else:
            score += 8
            threats.append(("LOW", "HIDDEN WHOIS", "Domain creation date unavailable or hidden"))

    score = min(score, 100)
    return score, threats, host

def scan_target(raw_url):
    w = term_width()
    target_url = raw_url if raw_url.startswith(("http://", "https://", "javascript:", "data:", "file:")) else "http://" + raw_url

    pulse_scanner("PHASE 1 // RESOLVE", duration=1.1)
    final_url, html_text, resp_headers, history_chain, _ = fetch_page(target_url)

    parsed = urlparse(final_url)
    host = (parsed.netloc.split(":")[0] or raw_url).lower()
    is_ip = bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host))

    pulse_scanner("PHASE 2 // ACCESS", duration=1.2)
    access_flags, access_details, perm_policy = detect_all_permissions_and_access(html_text, resp_headers, raw_url)

    pulse_scanner("PHASE 3 // THREATS", duration=1.2)
    ssl_ok, _ = inspect_ssl(host) if not is_ip and host else (False, None)
    domain_age = None if is_ip else fetch_domain_age(host)

    score, threats, clean_host = detect_phishing_and_malicious_link(
        raw_url, final_url, history_chain, html_text, ssl_ok, domain_age, is_ip
    )

    if any(access_flags.values()):
        extra_access = sum(8 for v in access_flags.values() if v)
        score = min(score + min(extra_access, 25), 100)

    combined_signals = list(threats) + list(access_details)
    detection_animation(combined_signals)

    if score >= 70:
        verdict_plain = "CRITICAL / PHISHING & MALICIOUS"
        verdict_col = Fore.RED
    elif score >= 35:
        verdict_plain = "SUSPICIOUS / RISK OR ACCESS"
        verdict_col = Fore.YELLOW
    else:
        verdict_plain = "LOW RISK / CLEAN TARGET"
        verdict_col = Fore.GREEN

    cam_txt = "DETECTED" if access_flags["camera"] else "NOT DETECTED"
    mic_txt = "DETECTED" if access_flags["microphone"] else "NOT DETECTED"
    loc_txt = "DETECTED" if access_flags["location"] else "NOT DETECTED"
    net_txt = "DETECTED" if (access_flags["clipboard"] or access_flags["screen_webrtc"]) else "NOT DETECTED"
    dev_txt = "DETECTED" if (access_flags["sensors_device"] or access_flags["file_contacts"] or access_flags["notifications"]) else "NOT DETECTED"
    ssl_txt = "ACTIVE (HTTPS)" if ssl_ok else "NONE (HTTP)"
    age_txt = "N/A (IP)" if is_ip else (f"{domain_age} Days" if domain_age is not None else "Unknown")

    print(box_top(w, Fore.CYAN))
    print(box_line("CODEX BD // FULL RECON & DETECTION REPORT", w, Fore.CYAN, Fore.WHITE, True))
    print(box_mid(w, Fore.CYAN))
    print(box_line(f"Host      : {clean_host}", w, Fore.CYAN, Fore.YELLOW, False))
    print(box_line(f"Final URL : {final_url}", w, Fore.CYAN, Fore.YELLOW, False))
    print(box_line(f"Camera    : {cam_txt}", w, Fore.CYAN, Fore.RED if access_flags["camera"] else Fore.GREEN, access_flags["camera"]))
    print(box_line(f"Mic       : {mic_txt}", w, Fore.CYAN, Fore.RED if access_flags["microphone"] else Fore.GREEN, access_flags["microphone"]))
    print(box_line(f"Location  : {loc_txt}", w, Fore.CYAN, Fore.RED if access_flags["location"] else Fore.GREEN, access_flags["location"]))
    print(box_line(f"Clip/Web  : {net_txt}", w, Fore.CYAN, Fore.RED if (access_flags["clipboard"] or access_flags["screen_webrtc"]) else Fore.GREEN, False))
    print(box_line(f"Dev/File  : {dev_txt}", w, Fore.CYAN, Fore.RED if (access_flags["sensors_device"] or access_flags["file_contacts"] or access_flags["notifications"]) else Fore.GREEN, False))
    print(box_line(f"SSL / Age : {ssl_txt} | {age_txt}", w, Fore.CYAN, Fore.CYAN, False))
    print(box_mid(w, Fore.CYAN))
    print(f"{Fore.CYAN}{Style.BRIGHT}║ {Fore.WHITE}Risk Meter: {risk_meter(score)}")
    print(box_line(f"Verdict   : {verdict_plain}", w, Fore.CYAN, verdict_col, True))
    print(box_bot(w, Fore.CYAN))
    print("")

    if perm_policy:
        for ln in textwrap.wrap(f"[POLICY] {perm_policy}", width=max(w - 2, 28)):
            print(f"  {Fore.MAGENTA}{ln}")
        print("")

    if combined_signals:
        print(f"  {Fore.YELLOW}{Style.BRIGHT}[DETECTED ITEMS SUMMARY]")
        for sev, cat, detail in combined_signals:
            sc = Fore.RED + Style.BRIGHT if sev in ("CRITICAL", "HIGH") else (Fore.YELLOW if sev == "MED" else Fore.CYAN)
            wrapped = textwrap.wrap(f"[{sev}] <{cat}> {detail}", width=max(w - 4, 28))
            for idx_l, ln in enumerate(wrapped):
                if idx_l == 0:
                    print(f"   {sc}{ln}")
                else:
                    print(f"     {Fore.WHITE}{ln}")
        print("")
    else:
        print(f"  {Fore.GREEN}{Style.BRIGHT}[CLEAN] No threats or permission access detected.\n")

def run():
    while True:
        banner()
        user_input = input(Fore.CYAN + Style.BRIGHT + "[CODEX BD >>] Target URL ('exit' to quit): " + Fore.WHITE).strip()
        if user_input.lower() == "exit":
            print("")
            type_print("  [*] CODEX BD closed. Stay safe, Khokon Talukdar (codexbd).", delay=0.01, color=Fore.GREEN)
            print("")
            break
        if not user_input:
            continue
        print("")
        scan_target(user_input)
        input(Fore.CYAN + Style.BRIGHT + "  Press ENTER to continue..." + Style.RESET_ALL)

if __name__ == "__main__":
    run()
