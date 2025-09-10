#!/usr/bin/env python3
"""
Create a simple icon for SubScan Pro
"""

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPainter, QPen, QBrush, QFont, QPixmap
from PyQt6.QtCore import Qt, QRect
import sys

def create_icon():
    """Create a simple icon for the application"""
    app = QApplication(sys.argv)
    
    # Create a 64x64 pixmap
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    
    # Background circle
    painter.setBrush(QBrush(Qt.GlobalColor.darkBlue))
    painter.setPen(QPen(Qt.GlobalColor.cyan, 2))
    painter.drawEllipse(4, 4, 56, 56)
    
    # Search icon (magnifying glass)
    painter.setPen(QPen(Qt.GlobalColor.white, 3))
    painter.drawArc(16, 16, 24, 24, 0, 360)
    painter.drawLine(36, 36, 48, 48)
    
    # "S" for SubScan
    painter.setFont(QFont("Arial", 20, QFont.Weight.Bold))
    painter.setPen(QPen(Qt.GlobalColor.cyan, 2))
    painter.drawText(QRect(0, 0, 64, 64), Qt.AlignmentFlag.AlignCenter, "S")
    
    painter.end()
    
    # Save the icon
    pixmap.save("/home/f/Desktop/subs/icon.png")
    print("✅ Icon created successfully: icon.png")
    
    app.quit()

if __name__ == "__main__":
    create_icon()
