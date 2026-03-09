# GovVerify — AI-Based Fake Government Document Detection System

## Overview
A full-stack web application that uses OCR and AI to detect fake/tampered government documents.

## Features
- User Authentication (Citizen + Government Officer roles)
- OCR Text Extraction (Tesseract / fallback simulation)
- AI Document Classification (Income, Caste, Degree Certificates, etc.)
- Multi-factor Fraud Detection with Fraud Score (0–100%)
- Real-time Fraud Alerts on Officer Dashboard
- Document History & Verification Reports
- Clean, modern government-style dark UI

## Quick Start

### 1. Install System Dependencies (Tesseract OCR)

**Ubuntu/Debian:**
```bash
sudo apt update && sudo apt install -y tesseract-ocr poppler-utils
```

**macOS:**
```bash
brew install tesseract poppler
```

**Windows:**
Download from: https://github.com/UB-Mannheim/tesseract/wiki

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
python app.py
```

### 4. Open in Browser
Visit: http://localhost:5000

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Government Officer | officer@gov.in | officer123 |
| Citizen | citizen@example.com | citizen123 |

## Project Structure
```
govdoc_project/
├── app.py                      # Main Flask app + routes + DB models
├── requirements.txt
├── models/
│   ├── document_classifier.py  # Keyword-based document classification
│   └── fraud_detection.py      # Multi-factor fraud scoring engine
├── templates/
│   ├── base.html               # Base layout with navbar
│   ├── login.html              # Login page
│   ├── register.html           # Registration with role selection
│   ├── dashboard.html          # Officer + Citizen dashboards
│   ├── upload.html             # Drag-and-drop document upload
│   ├── results.html            # Detailed fraud analysis results
│   ├── documents.html          # Document history + filtering
│   └── error.html              # Error pages
├── static/
│   ├── css/style.css           # Full dark government UI
│   ├── js/main.js              # Client-side interactions
│   └── uploads/                # Uploaded document storage
├── database/
│   └── schema.sql              # SQL schema reference
└── utils/
    ├── ocr_extractor.py        # Tesseract OCR + fallback simulation
    └── notifications.py        # Fraud notification system
```

## Fraud Detection Checks
1. **Suspicious Text Patterns** — detects "fake", "specimen", "void", etc.
2. **Required Fields Validation** — checks for mandatory fields per doc type
3. **Income Value Anomalies** — flags unrealistic monetary values
4. **Date Validation** — detects future or impossible dates
5. **Layout Consistency** — checks document structure integrity
6. **Duplicate Detection** — MD5 hash comparison against existing docs

## Note on OCR
If Tesseract is not installed, the system uses a built-in text simulation
for demonstration purposes. Install Tesseract for real OCR functionality.
