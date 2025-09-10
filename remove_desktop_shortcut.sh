#!/bin/bash

# SubScan Pro Desktop Shortcut Remover
# This script removes the desktop shortcut for SubScan Pro

echo "SubScan Pro - Desktop Shortcut Remover"
echo "======================================"

DESKTOP_SHORTCUT="$HOME/Desktop/SubScanPro.desktop"
DESKTOP_APPLICATIONS="$HOME/.local/share/applications/SubScanPro.desktop"

# Remove desktop shortcut
if [ -f "$DESKTOP_SHORTCUT" ]; then
    rm "$DESKTOP_SHORTCUT"
    echo "✅ Desktop shortcut removed: $DESKTOP_SHORTCUT"
else
    echo "ℹ️  Desktop shortcut not found: $DESKTOP_SHORTCUT"
fi

# Remove applications menu entry
if [ -f "$DESKTOP_APPLICATIONS" ]; then
    rm "$DESKTOP_APPLICATIONS"
    echo "✅ Applications menu entry removed: $DESKTOP_APPLICATIONS"
else
    echo "ℹ️  Applications menu entry not found: $DESKTOP_APPLICATIONS"
fi

# Update desktop database
if command -v update-desktop-database &> /dev/null; then
    echo "Updating desktop database..."
    update-desktop-database "$HOME/.local/share/applications"
fi

echo ""
echo "✅ Desktop shortcut removal completed!"
echo "SubScan Pro shortcuts have been removed from your system."
