import re
import logging

logger = logging.getLogger(__name__)

# Keyword patterns for document classification
DOCUMENT_PATTERNS = {
    'Income Certificate': [
        r'\bincome\b', r'\bsalary\b', r'\bannual income\b', r'\bearnings\b',
        r'\brs\.?\s*\d+', r'\bincome certificate\b', r'\btahsildar\b',
        r'\bpoverty\b', r'\bbelow poverty\b', r'\bfinancial\b',
        r'\blakh\b', r'\brupees\b', r'\bmonthly income\b'
    ],
    'Caste Certificate': [
        r'\bcaste\b', r'\bcommunity\b', r'\bscheduled caste\b', r'\bsc\b',
        r'\bscheduled tribe\b', r'\bst\b', r'\bobc\b', r'\bother backward\b',
        r'\bcaste certificate\b', r'\breservation\b', r'\bsocial category\b',
        r'\bdistrict collector\b', r'\bsub-collector\b'
    ],
    'Degree Certificate': [
        r'\bdegree\b', r'\bbachelor\b', r'\bmaster\b', r'\bphd\b',
        r'\buniversity\b', r'\bcollege\b', r'\bgraduation\b', r'\bcgpa\b',
        r'\bgpa\b', r'\bmarks\b', r'\bpercentage\b', r'\broll no\b',
        r'\bregistration no\b', r'\bconvocation\b', r'\bbtech\b',
        r'\bba\b', r'\bbsc\b', r'\bmtech\b', r'\bmba\b'
    ],
    'Birth Certificate': [
        r'\bbirth\b', r'\bborn\b', r'\bdate of birth\b', r'\bdob\b',
        r'\bbirthplace\b', r'\bplace of birth\b', r'\bregistrar\b',
        r'\bbirth certificate\b', r'\bmother\b.*\bfather\b'
    ],
    'Domicile Certificate': [
        r'\bdomicile\b', r'\bresidence\b', r'\bresident\b', r'\bpermanent address\b',
        r'\bstate resident\b', r'\bdomicile certificate\b', r'\bnativity\b'
    ],
    'Ration Card': [
        r'\bration\b', r'\bration card\b', r'\bpds\b', r'\bfood grain\b',
        r'\bbelow poverty line\b', r'\bbpl\b', r'\bapl\b', r'\bfair price\b'
    ]
}


def classify_document(text):
    """
    Classify document type based on extracted text.
    Returns (document_type, confidence_score)
    """
    if not text or len(text.strip()) < 10:
        return 'Unknown Document', 0.0

    text_lower = text.lower()
    scores = {}

    for doc_type, patterns in DOCUMENT_PATTERNS.items():
        score = 0
        for pattern in patterns:
            matches = len(re.findall(pattern, text_lower))
            score += matches
        scores[doc_type] = score

    if not scores or max(scores.values()) == 0:
        return 'Unknown Document', 0.0

    best_type = max(scores, key=scores.get)
    total_matches = sum(scores.values())
    confidence = (scores[best_type] / max(total_matches, 1)) * 100

    # Normalize confidence to reasonable range
    confidence = min(confidence * 2, 98.0)

    return best_type, round(confidence, 1)


def get_document_categories():
    """Return list of all document categories."""
    return list(DOCUMENT_PATTERNS.keys()) + ['Unknown Document']
