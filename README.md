AerisRecon — AI-Powered Bug Bounty Reconnaissance Framework
Version: 2.2
Type: Professional Single-File Reconnaissance Tool
Primary Use: Bug Bounty Hunting & Authorized Security Assessment
What is AerisRecon?
AerisRecon is a powerful, modern, and feature-rich Python-based security reconnaissance tool designed to help bug bounty hunters, security researchers, and pentesters quickly map and analyze a target's attack surface.
It combines traditional recon techniques with AI intelligence to deliver actionable insights and professional-grade reports.
Key Highlights
Project Philosophy: Automate the repetitive parts of reconnaissance so you can focus on high-value hunting.
Name Meaning: "Aeris" evokes speed, agility, and precision (inspired by air/element of agility) — fitting for a fast-moving recon tool.
Core Capabilities
1. Reconnaissance & Discovery
Subdomain enumeration (DNS + common wordlist)
Full Nmap scanning on main target + all discovered subdomains
Nmap with decoy mode (--decoy) for stealth
Service version detection and technology fingerprinting
Git, .env, backup files, and sensitive path exposure checks
2. Vulnerability & Exposure Detection
Login page detection + lightweight ethical bruteforce testing
IDOR parameter discovery (heuristic)
Security headers analysis (CSP, CORS, HSTS, etc.)
Safe SQLi and XSS reflection checks
CVE detection using Nuclei + Nmap vuln scripts
3. AI-Powered Analysis
Supports multiple AI providers:
OpenRouter
OpenAI
Anthropic (Claude)
Groq
Ollama (local)
Smart model selection (uses stronger model when critical findings detected)
Generates professional bug bounty reports with:
Executive Summary
Risk Assessment
Technical Findings
Remediation Steps
4. Additional Features
Automated screenshots using Playwright
WHOIS, robots.txt, sitemap, and Wayback integration
Rich, beautiful terminal interface (using Rich library)
Organized output with timestamped folders
JSON + Markdown reports
Target Users
Bug Bounty Hunters
Independent Security Researchers
CTF Players
DevSecOps Engineers (for personal/authorized infrastructure testing)
Technical Stack
Python 3 + Asyncio
aiohttp, requests, BeautifulSoup, dnspython
Playwright (screenshots)
Nmap + Nuclei (external tools)
Rich (UI)
Multiple LLM providers
Important Note
Legal & Ethical Use Only
This tool is intended for authorized testing only — on systems you own or have explicit written permission to scan.