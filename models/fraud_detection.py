import re
import hashlib
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Suspicious text patterns
SUSPICIOUS_PATTERNS = [
    r'copy\s*of\s*copy',
    r'duplicate\s*copy',
    r'not\s*valid',
    r'cancelled',
    r'void',
    r'specimen',
    r'sample\s*only',
    r'for\s*demonstration',
    r'test\s*document',
    r'fake',
    r'forged',
    r'this is not',
]

# Abnormal income values (suspiciously round or too high/low)
INCOME_PATTERNS = [
    r'rs\.?\s*(\d+(?:,\d+)*(?:\.\d+)?)',
    r'rupees?\s*(\d+(?:,\d+)*)',
    r'income[:\s]+(\d+(?:,\d+)*)',
]

# Required fields per document type
REQUIRED_FIELDS = {
    'Income Certificate': [
        r'\bcertificate\s*(no|number|#)',
        r'\bdate\b',
        r'\bsignature\b|\bsigned\b|\bauthoriz',
        r'\bname\b',
    ],
    'Caste Certificate': [
        r'\bcertificate\s*(no|number|#)',
        r'\bdate\b',
        r'\bsignature\b|\bsigned\b|\bauthoriz',
        r'\bcaste\b|\bcommunity\b',
    ],
    'Degree Certificate': [
        r'\buniversity\b|\bcollege\b',
        r'\bregistration\b|\broll\s*no\b',
        r'\bdate\b|\byear\b',
        r'\bsignature\b|\bregistrar\b|\bprincipal\b',
    ],
    'Default': [
        r'\bdate\b',
        r'\bsignature\b|\bauthoriz',
    ]
}


def compute_text_hash(text):
    """Generate hash for duplicate detection."""
    # Normalize text for comparison
    normalized = re.sub(r'\s+', ' ', text.lower().strip())
    return hashlib.md5(normalized.encode()).hexdigest()


def check_suspicious_patterns(text):
    """Check for suspicious keywords/patterns in text."""
    text_lower = text.lower()
    found = []
    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, text_lower):
            found.append(pattern)
    return found


def check_income_values(text):
    """Check for abnormal income values."""
    issues = []
    text_lower = text.lower()

    for pattern in INCOME_PATTERNS:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            try:
                value_str = match.replace(',', '')
                value = float(value_str)

                # Flag unrealistic values
                if value > 100000000:  # > 10 Crore
                    issues.append(f"Unrealistically high income value: Rs. {match}")
                elif value < 100 and value > 0:  # Less than 100 rupees annual
                    issues.append(f"Suspiciously low income value: Rs. {match}")
                elif value == int(value) and len(str(int(value))) > 6:
                    # Perfectly round large number - slightly suspicious
                    issues.append(f"Suspiciously round income figure: Rs. {match}")
            except ValueError:
                pass

    return issues


def check_required_fields(text, doc_type):
    """Check if required fields are present for the document type."""
    text_lower = text.lower()
    fields = REQUIRED_FIELDS.get(doc_type, REQUIRED_FIELDS['Default'])
    missing = []

    for field_pattern in fields:
        if not re.search(field_pattern, text_lower):
            # Create human-readable field name
            field_name = field_pattern.replace(r'\b', '').replace('|', '/').replace(r'\s*', ' ')
            field_name = re.sub(r'[\\().*+?]', '', field_name).strip()
            missing.append(field_name)

    return missing


def check_date_validity(text):
    """Check if dates in the document are valid."""
    issues = []
    current_year = datetime.now().year

    # Find years in document
    years = re.findall(r'\b(19\d{2}|20\d{2})\b', text)
    for year in years:
        year_int = int(year)
        if year_int > current_year + 1:  # Future date (more than 1 year ahead)
            issues.append(f"Future date detected: {year}")
        elif year_int < 1947:  # Before Indian independence
            issues.append(f"Suspiciously old date: {year}")

    return issues


def check_layout_consistency(text, doc_type):
    """Check basic layout/structure consistency."""
    issues = []

    # Check minimum text length
    if len(text.strip()) < 50:
        issues.append("Document has very little text - possibly incomplete or tampered")

    # Check for repeated text blocks (copy-paste artifacts)
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    line_counts = {}
    for line in lines:
        if len(line) > 10:
            line_counts[line] = line_counts.get(line, 0) + 1

    repeated = [line for line, count in line_counts.items() if count > 2]
    if repeated:
        issues.append(f"Repeated text blocks detected ({len(repeated)} instances) - possible template artifact")

    return issues


def calculate_fraud_score(text, doc_type, existing_hashes=None):
    """
    Calculate fraud score (0-100) based on multiple checks.
    Returns (score, details_dict)
    """
    if not text or len(text.strip()) < 10:
        return 85.0, {
            'error': 'Unable to extract meaningful text from document',
            'suspicious_patterns': [],
            'missing_fields': [],
            'income_issues': [],
            'date_issues': [],
            'layout_issues': ['No readable text found'],
            'duplicate': False
        }

    score = 0.0
    details = {
        'suspicious_patterns': [],
        'missing_fields': [],
        'income_issues': [],
        'date_issues': [],
        'layout_issues': [],
        'duplicate': False
    }

    # 1. Suspicious pattern check (weight: 30 points)
    suspicious = check_suspicious_patterns(text)
    details['suspicious_patterns'] = suspicious
    if suspicious:
        score += min(30, len(suspicious) * 15)

    # 2. Missing required fields (weight: 25 points)
    missing = check_required_fields(text, doc_type)
    details['missing_fields'] = missing
    if missing:
        score += min(25, len(missing) * 8)

    # 3. Income value anomalies (weight: 20 points)
    income_issues = check_income_values(text)
    details['income_issues'] = income_issues
    if income_issues:
        score += min(20, len(income_issues) * 10)

    # 4. Date validity (weight: 15 points)
    date_issues = check_date_validity(text)
    details['date_issues'] = date_issues
    if date_issues:
        score += min(15, len(date_issues) * 8)

    # 5. Layout consistency (weight: 20 points)
    layout_issues = check_layout_consistency(text, doc_type)
    details['layout_issues'] = layout_issues
    if layout_issues:
        score += min(20, len(layout_issues) * 10)

    # 6. Duplicate detection (weight: 40 points)
    if existing_hashes is not None:
        text_hash = compute_text_hash(text)
        if text_hash in existing_hashes:
            details['duplicate'] = True
            score += 40

    # Cap score at 100
    score = min(score, 100.0)

    # Add small baseline if doc type is unknown
    if doc_type == 'Unknown Document' and score < 20:
        score += 15
        details['layout_issues'].append('Document type could not be identified')

    return round(score, 1), details


def get_recommendation(score, doc_type):
    """Get verification recommendation based on fraud score."""
    if score >= 85:
        return "REJECT - High probability of fraud. Do not accept this document."
    elif score >= 70:
        return "MANUAL VERIFICATION REQUIRED - Document shows suspicious characteristics."
    elif score >= 40:
        return "REVIEW RECOMMENDED - Minor anomalies detected. Secondary check advised."
    elif score >= 20:
        return "LIKELY AUTHENTIC - Document appears legitimate with minor concerns."
    else:
        return "VERIFIED - Document appears authentic."
