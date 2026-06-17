"""One-off generator for scripts/data/global_field_venues.csv

DEPRECATED: Rexive scope is CS/ECE only. This script generates non-CS venues
and must not be run. The output file (scripts/data/global_field_venues.csv) has
been pruned to CS/ECE-only rows by prune_non_cs_ece.py.
"""
import sys
print("ERROR: generate_global_field_venues.py is deprecated. Rexive scope is CS/ECE only.")
sys.exit(1)

# --- archived code below (do not execute) ---

from __future__ import annotations

import csv
from pathlib import Path

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
OUT = ROOT / "scripts" / "data" / "global_field_venues.csv"

# (acronym, title, link, category, rank, kind)
DATA: list[tuple[str, str, str, str, str, str]] = [
    ("ASCO", "ASCO Annual Meeting", "https://conferences.asco.org", "Medicine & Health Sciences", "A+", "conference"),
    ("ESMO", "ESMO Congress", "https://www.esmo.org", "Medicine & Health Sciences", "A+", "conference"),
    ("ACC", "American College of Cardiology Scientific Session", "https://accscientificsession.org", "Medicine & Health Sciences", "A+", "conference"),
    ("AHA Scientific Sessions", "AHA Scientific Sessions", "https://professional.heart.org", "Medicine & Health Sciences", "A+", "conference"),
    ("ATS", "American Thoracic Society International Conference", "https://conference.thoracic.org", "Medicine & Health Sciences", "A", "conference"),
    ("ERS", "ERS International Congress", "https://ersnet.org/congress", "Medicine & Health Sciences", "A", "conference"),
    ("IDWeek", "IDWeek", "https://idweek.org", "Medicine & Health Sciences", "A", "conference"),
    ("DDW", "Digestive Disease Week", "https://ddw.org", "Medicine & Health Sciences", "A+", "conference"),
    ("AAIC", "Alzheimer's Association International Conference", "https://aaic.alz.org", "Medicine & Health Sciences", "A", "conference"),
    ("SFN", "Society for Neuroscience Annual Meeting", "https://www.sfn.org", "Medicine & Health Sciences", "A+", "conference"),
    ("ADA", "American Diabetes Association Scientific Sessions", "https://professional.diabetes.org", "Medicine & Health Sciences", "A+", "conference"),
    ("EASD", "EASD Annual Meeting", "https://www.easd.org", "Medicine & Health Sciences", "A", "conference"),
    ("AAN", "American Academy of Neurology Annual Meeting", "https://www.aan.com/events", "Medicine & Health Sciences", "A+", "conference"),
    ("Circulation", "Circulation (Journal)", "https://www.ahajournals.org/journal/circ", "Medicine & Health Sciences", "A+", "journal"),
    ("JCO", "Journal of Clinical Oncology (Journal)", "https://ascopubs.org/journal/jco", "Medicine & Health Sciences", "A+", "journal"),
    ("Annals of Internal Medicine", "Annals of Internal Medicine (Journal)", "https://www.acpjournals.org/journal/aim", "Medicine & Health Sciences", "A+", "journal"),
    ("Keystone Symposia", "Keystone Symposia", "https://www.keystonesymposia.org", "Life Sciences & Biology", "A+", "conference"),
    ("ASHG", "American Society of Human Genetics Annual Meeting", "https://www.ashg.org/meetings", "Life Sciences & Biology", "A", "conference"),
    ("Nature Genetics", "Nature Genetics (Journal)", "https://www.nature.com/ng/", "Life Sciences & Biology", "A+", "journal"),
    ("Genome Research", "Genome Research (Journal)", "https://genome.cshlp.org", "Life Sciences & Biology", "A+", "journal"),
    ("Nucleic Acids Research", "Nucleic Acids Research (Journal)", "https://academic.oup.com/nar", "Life Sciences & Biology", "A+", "journal"),
    ("SIAM Annual Meeting", "SIAM Annual Meeting", "https://www.siam.org/conferences", "Physical Sciences & Mathematics", "A", "conference"),
    ("ICM", "International Congress of Mathematicians", "https://www.mathunion.org/icm", "Physical Sciences & Mathematics", "A+", "conference"),
    ("MRS Fall", "Materials Research Society Fall Meeting", "https://www.mrs.org", "Physical Sciences & Mathematics", "A+", "conference"),
    ("Nature Physics", "Nature Physics (Journal)", "https://www.nature.com/nphys/", "Physical Sciences & Mathematics", "A+", "journal"),
    ("Nature Chemistry", "Nature Chemistry (Journal)", "https://www.nature.com/nchem/", "Physical Sciences & Mathematics", "A+", "journal"),
    ("Annals of Mathematics", "Annals of Mathematics (Journal)", "https://annals.math.princeton.edu", "Physical Sciences & Mathematics", "A+", "journal"),
    ("IEEE ICC", "IEEE International Conference on Communications", "https://icc2025.ieee-icc.org", "Engineering & Technology", "A", "conference"),
    ("ASME IMECE", "ASME International Mechanical Engineering Congress", "https://event.asme.org/IMECE", "Engineering & Technology", "A", "conference"),
    ("Applied Energy", "Applied Energy (Journal)", "https://www.sciencedirect.com/journal/applied-energy", "Engineering & Technology", "A+", "journal"),
    ("Journal of Political Economy", "Journal of Political Economy (Journal)", "https://www.journals.uchicago.edu/journals/jpe", "Business & Economics", "A+", "journal"),
    ("Strategic Management Journal", "Strategic Management Journal (Journal)", "https://onlinelibrary.wiley.com/journal/10970266", "Business & Economics", "A+", "journal"),
    ("ECIS", "European Conference on Information Systems", "https://ecis.eu", "Business & Economics", "A", "conference"),
    ("ISA", "International Studies Association Annual Convention", "https://www.isanet.org", "Social Sciences & Humanities", "A", "conference"),
    ("Nature Human Behaviour", "Nature Human Behaviour (Journal)", "https://www.nature.com/nathumbehav/", "Social Sciences & Humanities", "A+", "journal"),
    ("American Journal of Sociology", "American Journal of Sociology (Journal)", "https://www.journals.uchicago.edu/journals/ajs", "Social Sciences & Humanities", "A+", "journal"),
    ("Law and Society Association", "Law and Society Association Annual Meeting", "https://www.lawandsociety.org", "Law & Legal Studies", "A", "conference"),
    ("Columbia Law Review", "Columbia Law Review (Journal)", "https://columbialawreview.org", "Law & Legal Studies", "A+", "journal"),
    ("CAA", "College Art Association Annual Conference", "https://www.collegeart.org", "Arts & Humanities", "A", "conference"),
    ("PMLA", "PMLA (Journal)", "https://www.cambridge.org/core/journals/pmla", "Arts & Humanities", "A+", "journal"),
    ("Goldschmidt", "Goldschmidt Conference", "https://goldschmidt.info", "Environmental & Earth Sciences", "A+", "conference"),
    ("Nature Climate Change", "Nature Climate Change (Journal)", "https://www.nature.com/nclimate/", "Environmental & Earth Sciences", "A+", "journal"),
    ("IFT", "Institute of Food Technologists Annual Meeting", "https://www.iftevent.org", "Agriculture & Food Sciences", "A", "conference"),
    ("Food Chemistry", "Food Chemistry (Journal)", "https://www.sciencedirect.com/journal/food-chemistry", "Agriculture & Food Sciences", "A+", "journal"),
    ("Review of Educational Research", "Review of Educational Research (Journal)", "https://journals.sagepub.com/home/rer", "Education", "A+", "journal"),
    ("Nature Communications", "Nature Communications (Journal)", "https://www.nature.com/ncomms/", "Multidisciplinary", "A+", "journal"),
    ("eLife", "eLife (Journal)", "https://elifesciences.org", "Multidisciplinary", "A+", "journal"),
]


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["acronym", "title", "link", "category", "rank", "kind"])
        w.writerows(DATA)
    print(f"Wrote {len(DATA)} rows to {OUT}")


if __name__ == "__main__":
    main()
