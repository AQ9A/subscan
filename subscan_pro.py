#!/usr/bin/env python3
"""
SubScan Pro - Cross-platform subdomain enumeration tool
A PyQt6-based desktop application for subdomain discovery using findomain, subfinder, and assetfinder
"""

import sys
import os
import time
import shutil
import tempfile
import subprocess
import threading
from datetime import datetime
from pathlib import Path
from typing import Set, List, Optional
import re
import socket
import dns.resolver

import requests
import tldextract
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QTableWidget,
    QTableWidgetItem, QProgressBar, QGroupBox, QMessageBox, QFileDialog,
    QHeaderView, QFrame, QSplitter, QScrollArea, QCheckBox
)
from PyQt6.QtCore import (
    QThread, pyqtSignal, QTimer, Qt, QPropertyAnimation, QEasingCurve,
    QRect, QSize
)
from PyQt6.QtGui import QFont, QPalette, QColor, QIcon


class SubdomainEnumerator(QThread):
    """Thread for subdomain enumeration to keep UI responsive"""
    
    progress_updated = pyqtSignal(int, str)  # progress, status
    subdomain_found = pyqtSignal(str)  # subdomain
    log_message = pyqtSignal(str)  # log message
    finished_enumeration = pyqtSignal(list)  # final subdomains list
    error_occurred = pyqtSignal(str)  # error message
    
    def __init__(self, domain: str, output_dir: str, verify_subdomains: bool = True):
        super().__init__()
        self.domain = domain
        self.output_dir = output_dir
        self.verify_subdomains = verify_subdomains
        self.is_running = False
        self.temp_dir = tempfile.mkdtemp()
        
    def run(self):
        """Main enumeration process"""
        try:
            self.is_running = True
            self.log_message.emit("🚀 Starting subdomain enumeration...")
            
            # Step 1: Enumerate with external tools
            self.progress_updated.emit(10, "Running external tools...")
            self.log_message.emit("🔧 Running findomain, subfinder, and assetfinder...")
            
            found_subdomains = set()
            
            # Run findomain
            findomain_results = self._run_findomain()
            found_subdomains.update(findomain_results)
            self.log_message.emit(f"✅ findomain found {len(findomain_results)} subdomains")
            
            # Run subfinder
            subfinder_results = self._run_subfinder()
            found_subdomains.update(subfinder_results)
            self.log_message.emit(f"✅ subfinder found {len(subfinder_results)} subdomains")
            
            # Run assetfinder
            assetfinder_results = self._run_assetfinder()
            found_subdomains.update(assetfinder_results)
            self.log_message.emit(f"✅ assetfinder found {len(assetfinder_results)} subdomains")
            
            if not self.is_running:
                return
                
            # Step 2: Normalize and deduplicate
            self.progress_updated.emit(70, "Normalizing subdomains...")
            self.log_message.emit("🔍 Normalizing and deduplicating subdomains...")
            
            normalized_subdomains = self._normalize_and_deduplicate(list(found_subdomains))
            self.log_message.emit(f"📊 Found {len(normalized_subdomains)} unique subdomains")
            
            if not normalized_subdomains:
                self.log_message.emit("⚠️ No valid subdomains found")
                self.finished_enumeration.emit([])
                return
            
            # Step 3: Verify subdomains with httpx if enabled
            if self.verify_subdomains and normalized_subdomains:
                self.progress_updated.emit(85, "Verifying subdomains with httpx...")
                self.log_message.emit("🔍 Verifying subdomains with httpx (this may take a while)...")
                
                # Use httpx to check which subdomains are actually working
                working_subdomains = self._run_httpx(normalized_subdomains)
                
                if working_subdomains:
                    normalized_subdomains = working_subdomains
                    self.log_message.emit(f"📊 httpx verification complete: {len(working_subdomains)} working subdomains found")
                else:
                    self.log_message.emit("⚠️ httpx verification failed, using original results")
            
            # Step 4: Save results
            if self.is_running and normalized_subdomains:
                self.progress_updated.emit(95, "Saving results...")
                self.log_message.emit("💾 Saving results to file...")
                
                # Create output directory if it doesn't exist
                os.makedirs(self.output_dir, exist_ok=True)
                
                # Generate filename with timestamp
                timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                filename = f"subdomains-{self.domain}-{timestamp}.txt"
                filepath = os.path.join(self.output_dir, filename)
                
                # Sort subdomains and write to file
                sorted_subdomains = sorted(normalized_subdomains)
                with open(filepath, 'w', encoding='utf-8') as f:
                    for subdomain in sorted_subdomains:
                        f.write(f"{subdomain}\n")
                
                self.log_message.emit(f"✅ Results saved to: {filepath}")
                self.log_message.emit(f"📊 Total subdomains found: {len(sorted_subdomains)}")
                
                # Emit each subdomain for the UI
                for subdomain in sorted_subdomains:
                    self.subdomain_found.emit(subdomain)
                
                self.finished_enumeration.emit(sorted_subdomains)
            else:
                self.finished_enumeration.emit([])
                
        except Exception as e:
            self.error_occurred.emit(f"Enumeration error: {str(e)}")
        finally:
            self.is_running = False
            self._cleanup()
    
    def stop(self):
        """Stop the enumeration process"""
        self.is_running = False
        self.log_message.emit("⏹️ Stopping enumeration...")
    
    def _run_findomain(self) -> List[str]:
        """Run findomain tool"""
        try:
            self.log_message.emit("🔧 Running findomain...")
            # Try different possible paths for findomain
            findomain_paths = ["findomain", "/usr/local/bin/findomain", "/home/f/go/bin/findomain"]
            cmd = None
            for path in findomain_paths:
                if shutil.which(path):
                    cmd = [path, "-t", self.domain, "-q"]
                    break
            
            if not cmd:
                self.log_message.emit("❌ findomain not found in PATH")
                return []
                
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            self.log_message.emit(f"findomain exit code: {result.returncode}")
            if result.stderr:
                self.log_message.emit(f"findomain stderr: {result.stderr[:200]}...")
            
            subdomains = []
            for line in result.stdout.strip().split('\n'):
                line = line.strip().lower()
                if line and self.domain in line and line != self.domain:
                    if line.count('.') >= 2 and not line.startswith('*'):
                        subdomains.append(line)
            
            self.log_message.emit(f"findomain found {len(subdomains)} subdomains")
            return subdomains
        except Exception as e:
            self.log_message.emit(f"findomain error: {str(e)}")
            return []
    
    def _run_subfinder(self) -> List[str]:
        """Run subfinder tool"""
        try:
            self.log_message.emit("🔧 Running subfinder...")
            # Try different possible paths for subfinder
            subfinder_paths = ["subfinder", "/usr/local/bin/subfinder", "/home/f/go/bin/subfinder"]
            cmd = None
            for path in subfinder_paths:
                if shutil.which(path):
                    cmd = [path, "-d", self.domain, "-silent", "-o", os.path.join(self.temp_dir, "subfinder.txt")]
                    break
            
            if not cmd:
                self.log_message.emit("❌ subfinder not found in PATH")
                return []
                
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            self.log_message.emit(f"subfinder exit code: {result.returncode}")
            if result.stderr:
                self.log_message.emit(f"subfinder stderr: {result.stderr[:200]}...")
            
            subdomains = []
            # Try to read from output file first
            output_file = os.path.join(self.temp_dir, "subfinder.txt")
            if os.path.exists(output_file):
                with open(output_file, 'r') as f:
                    for line in f:
                        line = line.strip().lower()
                        if line and self.domain in line and line != self.domain:
                            if line.count('.') >= 2 and not line.startswith('*'):
                                subdomains.append(line)
            else:
                # Fallback to stdout
                for line in result.stdout.strip().split('\n'):
                    line = line.strip().lower()
                    if line and self.domain in line and line != self.domain:
                        if line.count('.') >= 2 and not line.startswith('*'):
                            subdomains.append(line)
            
            self.log_message.emit(f"subfinder found {len(subdomains)} subdomains")
            return subdomains
        except Exception as e:
            self.log_message.emit(f"subfinder error: {str(e)}")
            return []
    
    def _run_assetfinder(self) -> List[str]:
        """Run assetfinder tool"""
        try:
            self.log_message.emit("🔧 Running assetfinder...")
            # Try different possible paths for assetfinder
            assetfinder_paths = ["assetfinder", "/usr/local/bin/assetfinder", "/home/f/go/bin/assetfinder"]
            cmd = None
            for path in assetfinder_paths:
                if shutil.which(path):
                    cmd = [path, "-subs-only", self.domain]
                    break
            
            if not cmd:
                self.log_message.emit("❌ assetfinder not found in PATH")
                return []
                
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            self.log_message.emit(f"assetfinder exit code: {result.returncode}")
            if result.stderr:
                self.log_message.emit(f"assetfinder stderr: {result.stderr[:200]}...")
            
            subdomains = []
            for line in result.stdout.strip().split('\n'):
                line = line.strip().lower()
                if line and self.domain in line and line != self.domain:
                    if line.count('.') >= 2 and not line.startswith('*'):
                        subdomains.append(line)
            
            self.log_message.emit(f"assetfinder found {len(subdomains)} subdomains")
            return subdomains
        except Exception as e:
            self.log_message.emit(f"assetfinder error: {str(e)}")
            return []
    
    def _run_httpx(self, subdomains: List[str]) -> List[str]:
        """Run httpx to check which subdomains are actually working"""
        try:
            if not subdomains:
                return []
                
            self.log_message.emit("🔧 Running httpx to verify working subdomains...")
            httpx_paths = ["/home/f/go/bin/httpx", "httpx", "/usr/local/bin/httpx"]
            cmd = None
            for path in httpx_paths:
                if shutil.which(path):
                    cmd = [path, "-silent", "-status-code", "-title", "-tech-detect", "-threads", "50", "-timeout", "10"]
                    break
            
            if not cmd:
                self.log_message.emit("❌ httpx not found in PATH")
                return subdomains  # Return original list if httpx not available
            
            # Write subdomains to temporary file with http:// prefix
            temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt')
            temp_file.write('\n'.join([f"http://{subdomain}" for subdomain in subdomains]))
            temp_file.close()
            
            try:
                cmd.extend(["-l", temp_file.name])
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                
                if result.returncode == 0:
                    working_subdomains = []
                    for line in result.stdout.split('\n'):
                        if line.strip() and ' ' in line:
                            # Extract subdomain from httpx output (format: https://subdomain [status] [title] [tech])
                            url = line.split()[0]
                            if url.startswith(('http://', 'https://')):
                                subdomain = url.replace('http://', '').replace('https://', '')
                                if subdomain in subdomains:
                                    working_subdomains.append(subdomain)
                    
                    self.log_message.emit(f"✅ httpx verified {len(working_subdomains)} working subdomains")
                    return working_subdomains
                else:
                    self.log_message.emit(f"❌ httpx error: {result.stderr}")
                    return subdomains  # Return original list if httpx fails
                    
            finally:
                # Clean up temp file
                try:
                    os.unlink(temp_file.name)
                except:
                    pass
                
        except subprocess.TimeoutExpired:
            self.log_message.emit("⏰ httpx timed out")
            return subdomains  # Return original list if httpx times out
        except Exception as e:
            self.log_message.emit(f"❌ httpx error: {str(e)}")
            return subdomains  # Return original list if httpx fails
    
    def _normalize_and_deduplicate(self, subdomains: List[str]) -> List[str]:
        """Normalize and deduplicate subdomains"""
        normalized = set()
        
        for subdomain in subdomains:
            try:
                # Basic cleaning
                subdomain = subdomain.strip().lower()
                
                # Remove wildcards and trailing dots
                subdomain = subdomain.replace('*.', '').rstrip('.')
                
                # Skip if empty or invalid
                if not subdomain or subdomain == self.domain:
                    continue
                
                # Validate TLD
                try:
                    extracted = tldextract.extract(subdomain)
                    if not extracted.suffix or not extracted.domain:
                        continue
                except:
                    continue
                
                # Additional validation
                if (subdomain.count('.') >= 2 and 
                    not subdomain.startswith('*') and 
                    self.domain in subdomain and 
                    subdomain != self.domain):
                    normalized.add(subdomain)
                    
            except Exception:
                continue
        
        return list(normalized)
    
    def _verify_subdomain(self, subdomain: str) -> bool:
        """Verify if a subdomain actually exists and is reachable"""
        try:
            # Set timeout for DNS resolution
            socket.setdefaulttimeout(3)
            
            # Try DNS resolution
            socket.gethostbyname(subdomain)
            return True
        except socket.gaierror:
            try:
                # Try DNS resolution with dns.resolver
                resolver = dns.resolver.Resolver()
                resolver.timeout = 2
                resolver.lifetime = 2
                dns.resolver.resolve(subdomain, 'A')
                return True
            except:
                return False
        except Exception:
            return False
        finally:
            # Reset timeout
            socket.setdefaulttimeout(None)
    
    def _cleanup(self):
        """Clean up temporary files"""
        try:
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except Exception:
            pass


class SubScanPro(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.enumerator = None
        self.init_ui()
        self.setup_output_directory()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("SubScan Pro - Subdomain Enumeration Tool")
        self.setGeometry(100, 100, 1400, 900)
        
        # Apply sophisticated multi-color professional theme
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0a0a0a, stop:0.5 #1a1a2e, stop:1 #16213e);
                color: #ffffff;
                font-family: 'Segoe UI', 'Inter', 'Arial', sans-serif;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #2d3748;
                border-radius: 16px;
                margin: 12px;
                padding-top: 20px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a202c, stop:1 #0f1419);
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 8px 16px;
                color: #ffffff;
                font-size: 15px;
                font-weight: bold;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2);
                border-radius: 8px;
                border: 1px solid #4a5568;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #667eea, stop:1 #764ba2);
                border: 2px solid #4a5568;
                color: #ffffff;
                padding: 12px 24px;
                border-radius: 10px;
                font-weight: bold;
                font-size: 13px;
                min-width: 120px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #7c3aed, stop:1 #8b5cf6);
                border-color: #a78bfa;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5b21b6, stop:1 #6d28d9);
                border-color: #7c3aed;
            }
            QPushButton:disabled {
                background: #374151;
                border-color: #4b5563;
                color: #6b7280;
            }
            QLineEdit {
                background: #1f2937;
                border: 2px solid #374151;
                border-radius: 10px;
                padding: 12px 16px;
                color: #ffffff;
                font-size: 14px;
                font-family: 'JetBrains Mono', 'Courier New', monospace;
            }
            QLineEdit:focus {
                border-color: #667eea;
                background: #111827;
            }
            QTextEdit {
                background: #0f1419;
                border: 2px solid #374151;
                border-radius: 10px;
                color: #ffffff;
                font-family: 'JetBrains Mono', 'Courier New', monospace;
                font-size: 12px;
                padding: 12px;
            }
            QTableWidget {
                background: #0f1419;
                border: 2px solid #374151;
                border-radius: 10px;
                color: #ffffff;
                gridline-color: #374151;
                font-size: 12px;
                font-family: 'JetBrains Mono', 'Courier New', monospace;
            }
            QTableWidget::item {
                padding: 10px;
                border-bottom: 1px solid #374151;
            }
            QTableWidget::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2);
                color: #ffffff;
                font-weight: bold;
            }
            QHeaderView::section {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #374151, stop:1 #1f2937);
                color: #a78bfa;
                padding: 12px;
                border: none;
                font-weight: bold;
                font-size: 13px;
            }
            QProgressBar {
                border: 2px solid #374151;
                border-radius: 10px;
                text-align: center;
                background: #0f1419;
                color: #ffffff;
                font-weight: bold;
                font-size: 12px;
                height: 24px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:0.5 #764ba2, stop:1 #f093fb);
                border-radius: 8px;
            }
            QLabel {
                color: #e5e7eb;
                font-size: 13px;
                font-weight: 500;
            }
            QCheckBox {
                color: #e5e7eb;
                font-size: 13px;
                font-weight: 500;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #4b5563;
                background: #1f2937;
            }
            QCheckBox::indicator:checked {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #667eea, stop:1 #764ba2);
                border-color: #a78bfa;
            }
            QScrollBar:vertical {
                background: #374151;
                width: 14px;
                border-radius: 7px;
            }
            QScrollBar::handle:vertical {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2);
                border-radius: 7px;
                min-height: 25px;
            }
            QScrollBar::handle:vertical:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7c3aed, stop:1 #8b5cf6);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout with better spacing
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Compact Professional Header
        header_frame = QFrame()
        header_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:0.3 #764ba2, stop:0.7 #f093fb, stop:1 #f5576c);
                border-radius: 10px;
                padding: 15px 20px;
                margin: 0px 0px 12px 0px;
                border: 2px solid #a78bfa;
            }
        """)
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(0)
        
        # Left side - Title and subtitle
        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(2)
        
        # Main title - smaller
        title_label = QLabel("🔍 SubScan Pro")
        title_label.setStyleSheet("""
            QLabel {
                color: #ffffff;
                font-size: 24px;
                font-weight: bold;
                background: transparent;
                font-family: 'Inter', 'Segoe UI', sans-serif;
            }
        """)
        left_layout.addWidget(title_label)
        
        # Compact subtitle
        subtitle_label = QLabel("Professional Subdomain Enumeration Tool")
        subtitle_label.setStyleSheet("""
            QLabel {
                color: #ffffff;
                font-size: 14px;
                background: transparent;
                font-weight: 500;
                font-family: 'Inter', 'Segoe UI', sans-serif;
                opacity: 0.9;
            }
        """)
        left_layout.addWidget(subtitle_label)
        
        header_layout.addLayout(left_layout)
        header_layout.addStretch()
        
        # Right side - Version info in a styled box
        version_frame = QFrame()
        version_frame.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.2);
                border-radius: 6px;
                padding: 8px 12px;
                border: 1px solid rgba(255, 255, 255, 0.3);
            }
        """)
        version_layout = QHBoxLayout(version_frame)
        version_layout.setContentsMargins(0, 0, 0, 0)
        
        version_label = QLabel("Enterprise v2.0")
        version_label.setStyleSheet("""
            QLabel {
                color: #ffffff;
                font-size: 12px;
                background: transparent;
                font-weight: 600;
                font-family: 'Inter', 'Segoe UI', sans-serif;
            }
        """)
        version_layout.addWidget(version_label)
        
        header_layout.addWidget(version_frame)
        
        main_layout.addWidget(header_frame)
        
        # Input and Options in one row
        input_options_layout = QHBoxLayout()
        
        # Input section
        input_group = QGroupBox("🎯 Target Domain")
        input_layout = QVBoxLayout(input_group)
        
        self.domain_input = QLineEdit()
        self.domain_input.setPlaceholderText("Enter target domain (e.g., example.com)")
        input_layout.addWidget(self.domain_input)
        
        # Buttons row
        buttons_layout = QHBoxLayout()
        self.run_button = QPushButton("🚀 Start Scan")
        self.run_button.clicked.connect(self.start_enumeration)
        buttons_layout.addWidget(self.run_button)
        
        self.stop_button = QPushButton("⏹️ Stop")
        self.stop_button.clicked.connect(self.stop_enumeration)
        self.stop_button.setEnabled(False)
        buttons_layout.addWidget(self.stop_button)
        
        input_layout.addLayout(buttons_layout)
        input_options_layout.addWidget(input_group, 2)
        
        # Options section
        options_group = QGroupBox("⚙️ Options")
        options_layout = QVBoxLayout(options_group)
        
        self.verify_checkbox = QCheckBox("Verify subdomains with httpx (shows only working ones)")
        self.verify_checkbox.setChecked(True)
        self.verify_checkbox.setToolTip("Use httpx to check which subdomains are actually working and accessible")
        options_layout.addWidget(self.verify_checkbox)
        
        # Add some spacing
        options_layout.addStretch()
        
        input_options_layout.addWidget(options_group, 1)
        main_layout.addLayout(input_options_layout)
        
        # Progress section
        progress_group = QGroupBox("📊 Progress")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        progress_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("Ready to scan...")
        progress_layout.addWidget(self.status_label)
        
        main_layout.addWidget(progress_group)
        
        # Results and Log in one row
        results_log_layout = QHBoxLayout()
        
        # Results section
        results_group = QGroupBox("📋 Results")
        results_layout = QVBoxLayout(results_group)
        
        # Sophisticated results counter with multi-color gradient
        counter_layout = QHBoxLayout()
        self.results_count = QLabel("Subdomains found: 0")
        self.results_count.setStyleSheet("""
            color: #ffffff; 
            font-weight: bold; 
            font-size: 16px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #667eea, stop:0.5 #764ba2, stop:1 #f093fb);
            padding: 12px 18px;
            border-radius: 10px;
            border: 2px solid #a78bfa;
            font-family: 'Inter', 'Segoe UI', sans-serif;
        """)
        counter_layout.addWidget(self.results_count)
        counter_layout.addStretch()
        
        clear_results_btn = QPushButton("🗑️ Clear Results")
        clear_results_btn.clicked.connect(self.clear_results)
        counter_layout.addWidget(clear_results_btn)
        
        results_layout.addLayout(counter_layout)
        
        # Results table
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(1)
        self.results_table.setHorizontalHeaderLabels(["Subdomain"])
        self.results_table.horizontalHeader().setStretchLastSection(True)
        self.results_table.setAlternatingRowColors(True)
        self.results_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        results_layout.addWidget(self.results_table)
        
        results_log_layout.addWidget(results_group, 2)
        
        # Log section
        log_group = QGroupBox("📝 Live Log")
        log_layout = QVBoxLayout(log_group)
        
        # Log controls
        log_controls = QHBoxLayout()
        clear_log_btn = QPushButton("🗑️ Clear Log")
        clear_log_btn.clicked.connect(self.clear_log)
        log_controls.addWidget(clear_log_btn)
        log_controls.addStretch()
        
        log_layout.addLayout(log_controls)
        
        # Log text area
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        
        results_log_layout.addWidget(log_group, 1)
        main_layout.addLayout(results_log_layout)
        
        # Set initial state
        self.update_ui_state(False)
    
    def setup_output_directory(self):
        """Setup the default output directory"""
        self.output_dir = os.path.expanduser("~/SubScanPro/exports")
        os.makedirs(self.output_dir, exist_ok=True)
        self.log_message(f"📁 Output directory: {self.output_dir}")
    
    def start_enumeration(self):
        """Start the subdomain enumeration process"""
        domain = self.domain_input.text().strip()
        
        if not domain:
            QMessageBox.warning(self, "Warning", "Please enter a domain to scan!")
            return
        
        # Clear previous results
        self.results_table.setRowCount(0)
        self.log_text.clear()
        
        # Start enumeration
        self.enumerator = SubdomainEnumerator(
            domain, 
            self.output_dir, 
            self.verify_checkbox.isChecked()
        )
        
        # Connect signals
        self.enumerator.progress_updated.connect(self.update_progress)
        self.enumerator.subdomain_found.connect(self.add_subdomain)
        self.enumerator.log_message.connect(self.log_message)
        self.enumerator.finished_enumeration.connect(self.enumeration_finished)
        self.enumerator.error_occurred.connect(self.enumeration_error)
        
        # Start the thread
        self.enumerator.start()
        self.update_ui_state(True)
        
        self.log_message(f"🚀 Starting scan for: {domain}")
    
    def stop_enumeration(self):
        """Stop the enumeration process"""
        if self.enumerator and self.enumerator.isRunning():
            self.enumerator.stop()
            self.enumerator.wait()
            self.log_message("⏹️ Scan stopped by user")
            self.update_ui_state(False)
    
    def clear_results(self):
        """Clear the results table"""
        self.results_table.setRowCount(0)
        self.results_count.setText("Subdomains found: 0")
        self.log_message("🗑️ Results cleared")
    
    def clear_log(self):
        """Clear the log text area"""
        self.log_text.clear()
    
    def add_subdomain(self, subdomain: str):
        """Add a subdomain to the results table"""
        row = self.results_table.rowCount()
        self.results_table.insertRow(row)
        self.results_table.setItem(row, 0, QTableWidgetItem(subdomain))
        
        # Update counter
        count = self.results_table.rowCount()
        self.results_count.setText(f"Subdomains found: {count}")
    
    def update_progress(self, value: int, status: str):
        """Update the progress bar and status"""
        self.progress_bar.setValue(value)
        self.status_label.setText(status)
    
    def log_message(self, message: str):
        """Add a message to the log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
        
        # Auto-scroll to bottom
        cursor = self.log_text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.log_text.setTextCursor(cursor)
    
    def enumeration_finished(self, subdomains: List[str]):
        """Handle enumeration completion"""
        self.update_ui_state(False)
        
        if subdomains:
            self.log_message(f"✅ Scan completed! Found {len(subdomains)} subdomains")
            
            # Show success notification
            QMessageBox.information(
                self, 
                "Scan Complete", 
                f"Found {len(subdomains)} subdomains!\n\nResults saved to:\n{self.output_dir}"
            )
        else:
            self.log_message("⚠️ No subdomains found")
            QMessageBox.warning(self, "No Results", "No subdomains were found for the target domain.")
    
    def enumeration_error(self, error: str):
        """Handle enumeration errors"""
        self.update_ui_state(False)
        self.log_message(f"❌ Error: {error}")
        QMessageBox.critical(self, "Error", f"An error occurred:\n{error}")
    
    def update_ui_state(self, running: bool):
        """Update UI state based on running status"""
        self.run_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        self.domain_input.setEnabled(not running)
        self.verify_checkbox.setEnabled(not running)
        
        if not running:
            self.progress_bar.setValue(0)
            self.status_label.setText("Ready to scan...")


def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    app.setApplicationName("SubScan Pro")
    app.setApplicationVersion("1.0")
    
    # Set application icon if available
    icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    window = SubScanPro()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()