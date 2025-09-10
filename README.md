# 🔍 SubScan Pro

**Professional Subdomain Enumeration Tool**

A simple cross-platform desktop application for subdomain enumeration built with Python 3.11+ and PyQt6.

## ✨ Features

- **Fast & Accurate**: Uses findomain, subfinder, and assetfinder
- **httpx Verification**: Shows only working subdomains
- **Professional UI**: Modern multi-color gradient design
- **Auto Export**: Results saved automatically
- **Cross-Platform**: Windows, macOS, and Linux

## 🚀 Quick Start

1. **Install tools**:
   ```bash
   # Install findomain
   wget https://github.com/Findomain/Findomain/releases/latest/download/findomain-linux
   chmod +x findomain-linux
   sudo mv findomain-linux /usr/local/bin/findomain

   # Install subfinder
   go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest

   # Install assetfinder
   go install github.com/tomnomnom/assetfinder@latest

   # Install httpx
   go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run**:
   ```bash
   python subscan_pro.py
   ```

## 📋 Requirements

- Python 3.11+
- findomain, subfinder, assetfinder, httpx
- PyQt6, requests, tldextract, dnspython

## 📁 Files

- `subscan_pro.py` - Main application
- `requirements.txt` - Python dependencies
- `README.md` - This file
- `LICENSE` - MIT License
- `install.sh` - Linux installation script
- `run.sh` - Linux run script
- `run.bat` - Windows run script
- `SubScanPro.desktop` - Desktop shortcut

## 🎯 Usage

1. Enter target domain
2. Enable httpx verification (recommended)
3. Click "Start Scan"
4. Results saved to `~/SubScanPro/exports/`

---

**Simple, Fast, Effective** 🚀