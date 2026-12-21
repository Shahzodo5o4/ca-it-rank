"""CA-IT Rank — Central Asia IT University Ranking, Phase I open-source index.

Reference implementation of Nizom v5.1 (open-source edition).
Operator: Tashkent University of Information Technologies named after
Muhammad al-Khwarizmi.

Everything in this package is designed to be recomputable from zero by any
third party from the published open data package (Nizom §29, §43).
"""

__version__ = "0.1.0"
NIZOM_VERSION = "5.1"
PHASE = 1

from .config import Config, load_config  # noqa: E402,F401
