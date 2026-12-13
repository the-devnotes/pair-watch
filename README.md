# pair-watch

Auto-pair wireless ADB on-device: watches Pictures/Screenshots for a new pairing-dialog screenshot, OCRs the 6-digit code + IP:port (tesseract), and runs `adb pair` while the dialog is still open (switching apps closes it).

Requirements: Termux + tesseract + Pillow + adb with wireless debugging pairing support.
