#!/usr/bin/env python3
"""
AEGISRECON PRO v2.2 - Complete AI-Powered Bug Bounty & Pentest Framework
Features: Subdomains + Nmap + Service Discovery + Login Bruteforce + IDOR + CVE Detection
"""

import asyncio
import json
import re
import socket
import subprocess
import os
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import aiohttp
import requests
import dns.resolver
import whois
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from dotenv import load_dotenv

load_dotenv()
console = Console()

# ====================== CONFIG ======================
TIMEOUT = 5
COMMON_PORTS = [21, 22, 25, 53, 80, 110, 143, 443, 445, 3306, 8080, 8443, 9000, 5000]
COMMON_SUBDOMAINS = ["www", "api", "dev", "admin", "mail", "vpn", "beta", "staging", "test", "prod", "internal", "cdn", "old"]
COMMON_DIRS = ["admin", "login", "dashboard", "backup", "uploads", "config", "api", "wp-admin"]
BACKUP_FILES = ["backup.zip", "db.sql", ".env", "config.bak"]

PROVIDERS = {
    "1": {
        "name": "OpenRouter",
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "default": "openrouter/free",
        "high": "openrouter/free"
    },
    "8": {
        "name": "Ollama",
        "url": "http://localhost:11434/api/chat",
        "default": "llama3",
        "high": "llama3"
    },
}

class AegisRecon:
    def __init__(self, target: str, ai_provider: str = "1", api_key: str = None):
        self.target_input = target if target.startswith(("http","https")) else f"https://{target}"
        self.target = urlparse(self.target_input).netloc
        self.ai_provider = ai_provider
        self.api_key = api_key or os.getenv("API_KEY")
        self.provider = PROVIDERS.get(ai_provider, PROVIDERS["1"])
        self.results = {"target": self.target, "scan_time": datetime.now().isoformat(), "findings": {}, "subdomains": []}

    # ==================== AUTO MODEL SELECTION ====================
    def select_best_model(self, findings):
        """Automatically selects best model based on findings severity"""
        findings_text = json.dumps(findings).lower()

        critical_keywords = [
            ".env", ".git", "cve", "critical", "high", "vuln", "sqli", "xss", "ssrf", "idor",
            "admin", "backup", "password", "credential", "jwt", "secret", "api_key", "exposure",
            "weak credential", "nuclei", "login"
        ]

        is_critical = any(keyword in findings_text for keyword in critical_keywords)

        if is_critical:
            console.print("[bold yellow]⚠️ Critical findings detected → Using High Performance Model[/]")
            return self.provider.get("high", self.provider["default"])
        else:
            console.print("[dim]Using cost-efficient model[/]")
            return self.provider["default"]

    # ==================== AI REPORT ====================
    def generate_ai_report(self):
        """Generate AI report with auto model selection"""
        model = self.select_best_model(self.results.get("findings", {}))

        prompt = f"""You are a professional red teamer and senior bug bounty hunter.

Target: {self.target}
Subdomains discovered: {len(self.results.get('subdomains', []))}
Scan Time: {self.results.get('scan_time')}

Key Findings:
{json.dumps(self.results.get('findings', {}), indent=2)[:6000]}

Generate a **professional, high-quality bug bounty report** with the following structure:
- Executive Summary
- Attack Surface Overview
- Critical & High Severity Findings (with evidence)
- CVE & Vulnerability Risks
- Business Impact
- Prioritized Remediation Steps
- Final Recommendations"""

        try:
            if self.provider["name"] == "Ollama":
                r = requests.post(
                    self.provider["url"],
                    json={"model": model, "messages": [{"role": "user", "content": prompt}]},
                    timeout=120
                )
                return r.json()["message"]["content"]

            else:  # OpenRouter
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "You are an expert cybersecurity analyst and bug bounty hunter."},
                        {"role": "user", "content": prompt}
                    ]
                }
                r = requests.post(self.provider["url"], headers=headers, json=payload, timeout=120)
                return r.json()["choices"][0]["message"]["content"]

        except Exception as e:
            return f"AI Report Error: {e}"

    # ==================== CORE METHODS ====================
    async def fetch(self, url):
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                async with session.get(url, ssl=False) as r:
                    return {"status": r.status, "headers": dict(r.headers), "body": await r.text(errors="ignore")}
        except:
            return None

    async def enumerate_all_subdomains(self):
        console.print("[cyan]Enumerating subdomains...[/]")
        found = []
        for sub in COMMON_SUBDOMAINS:
            host = f"{sub}.{self.target}"
            try:
                ip = socket.gethostbyname(host)
                found.append({"subdomain": host, "ip": ip})
            except:
                pass
        self.results["subdomains"] = found
        return found

    async def nmap_scan(self, target_host: str):
        try:
            cmd = ["nmap", "-sV", "-sC", "--script=vuln", "-T3", "--decoy", "RND:5", target_host]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            return result.stdout
        except:
            return "Nmap scan failed or not installed"

    async def scan_all_subdomains(self):
        console.print("[cyan]Scanning discovered subdomains...[/]")
        reports = {}
        for sub in self.results.get("subdomains", []):
            reports[sub["subdomain"]] = await self.nmap_scan(sub["subdomain"])
        self.results["findings"]["subdomain_nmap"] = reports

    def service_discovery(self, headers, body):
        tech = []
        server = headers.get("Server", "")
        if server: tech.append(server)
        if "php" in body.lower(): tech.append("PHP")
        if "wordpress" in body.lower(): tech.append("WordPress")
        if "jquery" in body.lower(): tech.append("jQuery")
        return tech

    def detect_login_pages(self, url, body):
        soup = BeautifulSoup(body, "html.parser")
        forms = soup.find_all("form")
        return [url for form in forms if any(pw in str(form).lower() for pw in ["password", "passwd", "login"])]

    async def light_login_bruteforce(self, login_url: str):
        console.print(f"[yellow]Testing common credentials on {login_url}...[/]")
        common_creds = [("admin", "admin"), ("admin", "password"), ("test", "test")]
        for user, pw in common_creds:
            try:
                r = requests.post(login_url, data={"username": user, "password": pw}, timeout=5)
                if r.status_code == 200 and ("welcome" in r.text.lower() or "dashboard" in r.text.lower()):
                    return f"⚠️ Possible weak credential found: {user}:{pw}"
            except:
                pass
        return "No weak credentials found in light test"

    def idor_discovery(self, body):
        patterns = re.findall(r'(?:id|user|account|profile)=(\d+)', body)
        return list(set(patterns))[:10]

    def cve_detection(self):
        try:
            result = subprocess.run(["nuclei", "-u", self.target_input, "-tags", "cve,exposure,vuln", "-severity", "high,critical"],
                                  capture_output=True, text=True, timeout=60)
            return result.stdout
        except:
            return "Nuclei not available"

    def check_exposures(self):
        paths = ["/.git/config", "/.env", "/backup.zip", "/config.bak"]
        exposed = []
        for p in paths:
            try:
                if requests.get(self.target_input + p, timeout=5, verify=False).status_code == 200:
                    exposed.append(p)
            except:
                pass
        return exposed

    def take_screenshot(self):
        try:
            Path("screenshots").mkdir(exist_ok=True)
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(self.target_input, timeout=15000)
                path = f"screenshots/{self.target.replace('.', '_')}.png"
                page.screenshot(path=path)
                browser.close()
                return path
        except:
            return "Screenshot failed"

    # ==================== MAIN RUN ====================
    async def run(self):
        console.print(Panel(f"[bold green]AEGISRECON PRO v2.2 - {self.target}[/]", title="🔥 FULL SPECTRUM RECON"))

        http = await self.fetch(self.target_input)
        if not http:
            console.print("[red]Target unreachable[/]")
            return

        headers, body = http["headers"], http["body"]

        with Progress(SpinnerColumn(), TextColumn("{task.description}")) as progress:
            task = progress.add_task("[cyan]Running Full Professional Scan...", total=100)

            await self.enumerate_all_subdomains()
            self.results["findings"]["nmap_main"] = await self.nmap_scan(self.target)
            await self.scan_all_subdomains()

            self.results["findings"]["services"] = self.service_discovery(headers, body)
            self.results["findings"]["login_pages"] = self.detect_login_pages(self.target_input, body)

            if self.results["findings"]["login_pages"]:
                for login_url in self.results["findings"]["login_pages"][:1]:
                    self.results["findings"]["bruteforce"] = await self.light_login_bruteforce(login_url)

            self.results["findings"]["idor_candidates"] = self.idor_discovery(body)
            self.results["findings"]["cve_nuclei"] = self.cve_detection()
            self.results["findings"]["exposures"] = self.check_exposures()
            self.results["findings"]["screenshot"] = self.take_screenshot()

            progress.update(task, advance=95)

        console.print("[cyan]Generating AI Report with Auto Model Selection...[/]")
        self.results["ai_report"] = self.generate_ai_report()

        # Save Results
        out_dir = Path(f"scans/{self.target}_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        out_dir.mkdir(parents=True, exist_ok=True)

        with open(out_dir / "full_scan.json", "w") as f:
            json.dump(self.results, f, indent=2, default=str)
        with open(out_dir / "ai_report.md", "w") as f:
            f.write(self.results["ai_report"])

        console.print(Panel("[bold green]SCAN COMPLETED SUCCESSFULLY[/]", title="✅"))
        console.print(f"[bold]Reports saved in:[/] {out_dir}")

# ====================== ENTRY POINT ======================
async def main():
    console.print(Panel("[bold cyan]AEGISRECON PRO v2.2 - Full Bug Bounty Arsenal[/]"))
    console.print("[yellow]⚠️  Use only on authorized targets![/]")

    target = input("Enter target domain/URL: ").strip()
    provider = input("AI Provider (1=OpenRouter, 8=Ollama) [1]: ") or "1"
    key = input("API Key (skip for Ollama): ").strip()

    recon = AegisRecon(target, provider, key)
    await recon.run()

if __name__ == "__main__":
    requests.packages.urllib3.disable_warnings()
    asyncio.run(main())