#!/bin/bash

# SubScan Pro Desktop Shortcut Installer
# This script creates a desktop shortcut for SubScan Pro

echo "SubScan Pro - Desktop Shortcut Installer"
echo "========================================"

# Get the current directory
CURRENT_DIR=$(pwd)
DESKTOP_FILE="$CURRENT_DIR/SubScanPro.desktop"
DESKTOP_SHORTCUT="$HOME/Desktop/SubScanPro.desktop"
DESKTOP_APPLICATIONS="$HOME/.local/share/applications/SubScanPro.desktop"

# Check if the desktop file exists
if [ ! -f "$DESKTOP_FILE" ]; then
    echo "❌ Error: SubScanPro.desktop not found in current directory"
    exit 1
fi

# Create icon if it doesn't exist
if [ ! -f "$CURRENT_DIR/icon.png" ]; then
    echo "Creating application icon..."
    python3 create_icon.py
fi

# Update the desktop file with the correct path
echo "Updating desktop file with current path: $CURRENT_DIR"
sed "s|/home/f/Desktop/subs|$CURRENT_DIR|g" "$DESKTOP_FILE" > "$DESKTOP_FILE.tmp"
mv "$DESKTOP_FILE.tmp" "$DESKTOP_FILE"

# Copy to Desktop
echo "Creating desktop shortcut..."
cp "$DESKTOP_FILE" "$DESKTOP_SHORTCUT"

# Copy to applications directory
echo "Installing to applications menu..."
mkdir -p "$HOME/.local/share/applications"
cp "$DESKTOP_FILE" "$DESKTOP_APPLICATIONS"

# Make executable
chmod +x "$DESKTOP_SHORTCUT"
chmod +x "$DESKTOP_APPLICATIONS"

# Update desktop database
if command -v update-desktop-database &> /dev/null; then
    echo "Updating desktop database..."
    update-desktop-database "$HOME/.local/share/applications"
fi

echo ""
echo "✅ Desktop shortcut created successfully!"
echo "📍 Desktop shortcut: $DESKTOP_SHORTCUT"
echo "📍 Applications menu: $DESKTOP_APPLICATIONS"
echo ""
echo "You can now:"
echo "1. Double-click the shortcut on your desktop"
echo "2. Find 'SubScan Pro' in your applications menu"
echo "3. Right-click the desktop shortcut to pin it to your dock/taskbar"
echo ""
echo "To remove the shortcut, run:"
echo "  rm '$DESKTOP_SHORTCUT'"
echo "  rm '$DESKTOP_APPLICATIONS'"
