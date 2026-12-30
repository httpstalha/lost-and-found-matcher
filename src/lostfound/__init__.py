"""Lost-and-found matching for universities, terminals and offices in Pakistan.

Pure-stdlib core: TF-IDF text similarity implemented from scratch, plus
category / colour / brand / location / date scoring, claim verification,
expiry, duplicate detection, analytics and Roman Urdu + English messages.
FastAPI, Streamlit and a CLI sit on top of the same core.
"""

from .matcher import MatchResult, find_matches, score_pair
from .models import Report
from .store import ReportStore

__all__ = ["Report", "ReportStore", "MatchResult", "find_matches", "score_pair"]
__version__ = "0.1.0"
