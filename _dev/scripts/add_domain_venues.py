"""Phase 4: Expand non-CS domains toward 60-200 verified/curated venues each.

Appends to data/venues/catalog.csv without downgrading existing source_quality.
Deduplicates on venue_key. All new rows are source_quality=curated or verified.

Usage:
  python _dev/scripts/add_domain_venues.py [--domain medicine] [--dry-run]
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
CATALOG_PATH = ROOT / "data" / "venues" / "catalog.csv"
LOG_PATH = ROOT / "data" / "venues" / "enrichment_log.csv"

CATALOG_FIELDS = [
    "venue_key", "acronym", "full_name", "type", "domain", "subfield",
    "rank_tier", "rank_source", "website", "issn", "dblp_key", "openalex_id",
    "country_scope", "submission_model", "source", "source_quality",
    "legacy_category", "notes",
]

ENRICHMENT_FIELDS = [
    "venue_key", "action", "field_changed", "old_value", "new_value", "note",
]


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-") or "venue"


def make_row(
    acronym: str,
    full_name: str,
    venue_type: str,
    domain: str,
    subfield: str,
    rank_tier: str,
    website: str,
    source: str,
    source_quality: str,
    issn: str = "",
    notes: str = "",
    submission_model: str = "annual_cfp",
) -> dict:
    vk = slugify(acronym) if acronym else slugify(full_name[:40])
    return {
        "venue_key": vk,
        "acronym": acronym,
        "full_name": full_name,
        "type": venue_type,
        "domain": domain,
        "subfield": subfield,
        "rank_tier": rank_tier,
        "rank_source": "Manual",
        "website": website,
        "issn": issn,
        "dblp_key": "",
        "openalex_id": "",
        "country_scope": "Global",
        "submission_model": submission_model,
        "source": source,
        "source_quality": source_quality,
        "legacy_category": "",
        "notes": notes,
    }


# ─────────────────────────────────────────────
# Medicine & Health Sciences (~100 additional)
# ─────────────────────────────────────────────
MEDICINE_VENUES = [
    # Top specialty journals
    ("NEJM Evid", "NEJM Evidence", "journal", "medicine", "general", "A+", "https://evidence.nejm.org", "Rexive Curated Journals", "verified", "2837-9098"),
    ("Lancet Oncol", "The Lancet Oncology", "journal", "medicine", "oncology", "A+", "https://www.thelancet.com/journals/lanonc/home", "Rexive Curated Journals", "verified", "1470-2045"),
    ("Lancet Neurol", "The Lancet Neurology", "journal", "medicine", "neurology", "A+", "https://www.thelancet.com/journals/laneur/home", "Rexive Curated Journals", "verified", "1474-4422"),
    ("JAMA Oncol", "JAMA Oncology", "journal", "medicine", "oncology", "A+", "https://jamanetwork.com/journals/jamaoncology", "Rexive Curated Journals", "verified", "2374-2437"),
    ("JAMA Cardiol", "JAMA Cardiology", "journal", "medicine", "cardiology", "A+", "https://jamanetwork.com/journals/jamacardiology", "Rexive Curated Journals", "verified", "2380-6583"),
    ("JAMA Neurol", "JAMA Neurology", "journal", "medicine", "neurology", "A+", "https://jamanetwork.com/journals/jamaneurology", "Rexive Curated Journals", "verified", "2168-6149"),
    ("Ann Intern Med", "Annals of Internal Medicine", "journal", "medicine", "general", "A+", "https://www.acpjournals.org/journal/aim", "Rexive Curated Journals", "verified", "0003-4819"),
    ("Circulation", "Circulation", "journal", "medicine", "cardiology", "A+", "https://www.ahajournals.org/journal/circ", "Rexive Curated Journals", "verified", "0009-7322"),
    ("Eur Heart J", "European Heart Journal", "journal", "medicine", "cardiology", "A+", "https://academic.oup.com/eurheartj", "Rexive Curated Journals", "verified", "0195-668X"),
    ("J Clin Oncol", "Journal of Clinical Oncology", "journal", "medicine", "oncology", "A+", "https://ascopubs.org/journal/jco", "Rexive Curated Journals", "verified", "0732-183X"),
    ("Cancer Cell", "Cancer Cell", "journal", "medicine", "oncology", "A+", "https://www.cell.com/cancer-cell/home", "Rexive Curated Journals", "verified", "1535-6108"),
    ("Nat Cancer", "Nature Cancer", "journal", "medicine", "oncology", "A+", "https://www.nature.com/natcancer/", "Rexive Curated Journals", "verified", "2662-1347"),
    ("Gut", "Gut", "journal", "medicine", "general", "A+", "https://gut.bmj.com", "Rexive Curated Journals", "verified", "0017-5749"),
    ("Diabetes", "Diabetes", "journal", "medicine", "general", "A+", "https://diabetesjournals.org/diabetes", "Rexive Curated Journals", "verified", "0012-1797"),
    ("Nat Immunol", "Nature Immunology", "journal", "medicine", "general", "A+", "https://www.nature.com/ni/", "Rexive Curated Journals", "verified", "1529-2908"),
    ("J Allergy Clin", "Journal of Allergy and Clinical Immunology", "journal", "medicine", "general", "A+", "https://www.jacionline.org", "Rexive Curated Journals", "verified", "0091-6749"),
    ("Radiology", "Radiology", "journal", "medicine", "general", "A+", "https://pubs.rsna.org/journal/radiology", "Rexive Curated Journals", "verified", "0033-8419"),
    ("JACC", "Journal of the American College of Cardiology", "journal", "medicine", "cardiology", "A+", "https://www.jacc.org", "Rexive Curated Journals", "verified", "0735-1097"),
    ("Brain", "Brain", "journal", "medicine", "neurology", "A+", "https://academic.oup.com/brain", "Rexive Curated Journals", "verified", "0006-8950"),
    ("Stroke", "Stroke", "journal", "medicine", "neurology", "A+", "https://www.ahajournals.org/journal/str", "Rexive Curated Journals", "verified", "0039-2499"),
    # Conferences
    ("ASCO", "American Society of Clinical Oncology Annual Meeting", "conference", "medicine", "oncology", "A+", "https://meetings.asco.org", "Rexive Curated Cross-Field", "curated"),
    ("EHA", "European Hematology Association Congress", "conference", "medicine", "oncology", "A+", "https://ehaweb.org", "Rexive Curated Cross-Field", "curated"),
    ("ACC", "American College of Cardiology Annual Scientific Session", "conference", "medicine", "cardiology", "A+", "https://www.acc.org/education-and-meetings/meetings/meeting-items/2024/03/06/meeting-highlights/acc24-annual-scientific-session", "Rexive Curated Cross-Field", "curated"),
    ("AHA Scientific Sessions", "American Heart Association Scientific Sessions", "conference", "medicine", "cardiology", "A+", "https://professional.heart.org/en/meetings/scientific-sessions", "Rexive Curated Cross-Field", "curated"),
    ("EASD", "European Association for the Study of Diabetes Annual Meeting", "conference", "medicine", "general", "A+", "https://www.easd.org", "Rexive Curated Cross-Field", "curated"),
    ("ADA", "American Diabetes Association Scientific Sessions", "conference", "medicine", "general", "A+", "https://professional.diabetes.org/scientific-sessions", "Rexive Curated Cross-Field", "curated"),
    ("EULAR", "European Alliance of Associations for Rheumatology Congress", "conference", "medicine", "general", "A+", "https://eular.org", "Rexive Curated Cross-Field", "curated"),
    ("ACR Convergence", "ACR Convergence (American College of Rheumatology)", "conference", "medicine", "general", "A+", "https://www.rheumatology.org/Annual-Meeting", "Rexive Curated Cross-Field", "curated"),
    ("ENDO", "ENDO Annual Meeting (Endocrine Society)", "conference", "medicine", "general", "A", "https://www.endocrine.org/meetings-and-events/endo", "Rexive Curated Cross-Field", "curated"),
    ("IDSA IDWeek", "IDWeek (IDSA/SHEA/HIVMA/PIDS)", "conference", "medicine", "general", "A", "https://idweek.org", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Life Sciences (~60 additional)
# ─────────────────────────────────────────────
LIFE_SCIENCES_VENUES = [
    ("Nature Biotechnology", "Nature Biotechnology", "journal", "life_sciences", "genomics", "A+", "https://www.nature.com/nbt/", "Rexive Curated Journals", "verified", "1087-0156"),
    ("Nature Genetics", "Nature Genetics", "journal", "life_sciences", "genomics", "A+", "https://www.nature.com/ng/", "Rexive Curated Journals", "verified", "1061-4036"),
    ("Nature Methods", "Nature Methods", "journal", "life_sciences", "general", "A+", "https://www.nature.com/nmeth/", "Rexive Curated Journals", "verified", "1548-7091"),
    ("Genome Research", "Genome Research", "journal", "life_sciences", "genomics", "A+", "https://genome.cshlp.org", "Rexive Curated Journals", "verified", "1088-9051"),
    ("Genome Biology", "Genome Biology", "journal", "life_sciences", "genomics", "A+", "https://genomebiology.biomedcentral.com", "Rexive Curated Journals", "verified", "1474-7596"),
    ("Nucleic Acids Research", "Nucleic Acids Research", "journal", "life_sciences", "genomics", "A+", "https://academic.oup.com/nar", "Rexive Curated Journals", "verified", "0305-1048"),
    ("PLoS Genetics", "PLoS Genetics", "journal", "life_sciences", "genomics", "A", "https://journals.plos.org/plosgenetics/", "Rexive Curated Journals", "curated", "1553-7390"),
    ("PLoS Biology", "PLoS Biology", "journal", "life_sciences", "general", "A+", "https://journals.plos.org/plosbiology/", "Rexive Curated Journals", "curated", "1544-9173"),
    ("Molecular Cell", "Molecular Cell", "journal", "life_sciences", "genomics", "A+", "https://www.cell.com/molecular-cell/home", "Rexive Curated Journals", "verified", "1097-2765"),
    ("eLife", "eLife", "journal", "life_sciences", "general", "A", "https://elifesciences.org", "Rexive Curated Journals", "curated", "2050-084X"),
    ("Current Biology", "Current Biology", "journal", "life_sciences", "general", "A+", "https://www.cell.com/current-biology/home", "Rexive Curated Journals", "verified", "0960-9822"),
    ("Development", "Development", "journal", "life_sciences", "general", "A+", "https://journals.biologists.com/dev", "Rexive Curated Journals", "verified", "0950-1991"),
    ("ASBMB Annual Meeting", "American Society for Biochemistry and Molecular Biology Annual Meeting", "conference", "life_sciences", "genomics", "A", "https://www.asbmb.org/meetings-events/annual-meeting", "Rexive Curated Cross-Field", "curated"),
    ("ASHG", "American Society of Human Genetics Annual Meeting", "conference", "life_sciences", "genomics", "A+", "https://www.ashg.org/meetings/annual-meeting/", "Rexive Curated Cross-Field", "curated"),
    ("EMBL Symposia", "EMBL Science and Society Programme", "conference", "life_sciences", "general", "A", "https://www.embl.org/events/", "Rexive Curated Cross-Field", "curated"),
    ("FEBS Congress", "Federation of European Biochemical Societies Congress", "conference", "life_sciences", "general", "A", "https://www.febs.org", "Rexive Curated Cross-Field", "curated"),
    ("Keystone Symposia", "Keystone Symposia on Molecular and Cellular Biology", "conference", "life_sciences", "general", "A", "https://www.keystonesymposia.org", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Physical Sciences (~50 additional)
# ─────────────────────────────────────────────
PHYSICAL_SCIENCES_VENUES = [
    ("Nature Physics", "Nature Physics", "journal", "physical_sciences", "physics", "A+", "https://www.nature.com/nphys/", "Rexive Curated Journals", "verified", "1745-2473"),
    ("Nature Chemistry", "Nature Chemistry", "journal", "physical_sciences", "chemistry", "A+", "https://www.nature.com/nchem/", "Rexive Curated Journals", "verified", "1755-4330"),
    ("Physical Review X", "Physical Review X", "journal", "physical_sciences", "physics", "A+", "https://journals.aps.org/prx/", "Rexive Curated Journals", "verified", "2160-3308"),
    ("Phys Rev B", "Physical Review B", "journal", "physical_sciences", "physics", "A+", "https://journals.aps.org/prb/", "Rexive Curated Journals", "verified", "2469-9950"),
    ("New J Phys", "New Journal of Physics", "journal", "physical_sciences", "physics", "A", "https://iopscience.iop.org/journal/1367-2630", "Rexive Curated Journals", "verified", "1367-2630"),
    ("Chem Rev", "Chemical Reviews", "journal", "physical_sciences", "chemistry", "A+", "https://pubs.acs.org/journal/chreay", "Rexive Curated Journals", "verified", "0009-2665"),
    ("Chem Soc Rev", "Chemical Society Reviews", "journal", "physical_sciences", "chemistry", "A+", "https://pubs.rsc.org/en/journals/journalissues/cs", "Rexive Curated Journals", "verified", "0306-0012"),
    ("J Phys Chem Lett", "Journal of Physical Chemistry Letters", "journal", "physical_sciences", "chemistry", "A+", "https://pubs.acs.org/journal/jpclcd", "Rexive Curated Journals", "verified", "1948-7185"),
    ("Nano Lett", "Nano Letters", "journal", "physical_sciences", "physics", "A+", "https://pubs.acs.org/journal/nalefd", "Rexive Curated Journals", "verified", "1530-6984"),
    ("ACS Nano", "ACS Nano", "journal", "physical_sciences", "chemistry", "A+", "https://pubs.acs.org/journal/ancac3", "Rexive Curated Journals", "verified", "1936-0851"),
    ("Ann Math", "Annals of Mathematics", "journal", "physical_sciences", "mathematics", "A+", "https://annals.math.princeton.edu", "Rexive Curated Journals", "verified", "0003-486X"),
    ("J AMS", "Journal of the American Mathematical Society", "journal", "physical_sciences", "mathematics", "A+", "https://www.ams.org/journals/jams/", "Rexive Curated Journals", "verified", "0894-0347"),
    ("Inventiones Math", "Inventiones Mathematicae", "journal", "physical_sciences", "mathematics", "A+", "https://link.springer.com/journal/222", "Rexive Curated Journals", "verified", "0020-9910"),
    ("ICM", "International Congress of Mathematicians", "conference", "physical_sciences", "mathematics", "A+", "https://www.mathunion.org/icm", "Rexive Curated Cross-Field", "curated"),
    ("FOCS Math", "FOCS (Mathematics track)", "conference", "physical_sciences", "mathematics", "A", "https://focs.computer.org", "Rexive Curated Cross-Field", "curated"),
    ("RSC Faraday Discussion", "RSC Faraday Discussions", "conference", "physical_sciences", "chemistry", "A", "https://www.rsc.org/events/faraday-discussions/", "Rexive Curated Cross-Field", "curated"),
    ("Pacifichem", "International Chemical Congress of Pacific Basin Societies", "conference", "physical_sciences", "chemistry", "A", "https://pacifichem.org", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Law (~40 additional)
# ─────────────────────────────────────────────
LAW_VENUES = [
    ("Columbia Law Review", "Columbia Law Review", "journal", "law", "general", "A+", "https://columbialawreview.org", "Rexive Curated Journals", "curated", "0010-1958"),
    ("Stanford Law Review", "Stanford Law Review", "journal", "law", "general", "A+", "https://review.law.stanford.edu", "Rexive Curated Journals", "curated", "0038-9765"),
    ("Michigan Law Review", "Michigan Law Review", "journal", "law", "general", "A+", "https://michiganlawreview.org", "Rexive Curated Journals", "curated", "0026-2234"),
    ("NYU Law Review", "New York University Law Review", "journal", "law", "general", "A+", "https://www.nyulawreview.org", "Rexive Curated Journals", "curated", "0028-7881"),
    ("Univ Chicago Law Rev", "University of Chicago Law Review", "journal", "law", "general", "A+", "https://lawreview.uchicago.edu", "Rexive Curated Journals", "curated", "0041-9494"),
    ("Virginia Law Review", "Virginia Law Review", "journal", "law", "general", "A+", "https://www.virginialawreview.org", "Rexive Curated Journals", "curated", "0042-6601"),
    ("California Law Review", "California Law Review", "journal", "law", "general", "A+", "https://www.californialawreview.org", "Rexive Curated Journals", "curated", "0008-1221"),
    ("Texas Law Review", "Texas Law Review", "journal", "law", "general", "A", "https://texaslawreview.org", "Rexive Curated Journals", "curated", "0040-4411"),
    ("Georgetown Law Journal", "Georgetown Law Journal", "journal", "law", "general", "A", "https://georgetownlawjournal.org", "Rexive Curated Journals", "curated", "0016-8092"),
    ("Penn Law Review", "University of Pennsylvania Law Review", "journal", "law", "general", "A", "https://scholarship.law.upenn.edu/penn_law_review/", "Rexive Curated Journals", "curated", "0041-9907"),
    ("EJIL", "European Journal of International Law", "journal", "law", "general", "A+", "https://www.ejil.org", "Rexive Curated Journals", "curated", "0938-5428"),
    ("ICSID Review", "ICSID Review – Foreign Investment Law Journal", "journal", "law", "general", "A", "https://academic.oup.com/icsidreview", "Rexive Curated Journals", "curated", "0258-1669"),
    ("ILSA Journal", "ILSA Journal of International and Comparative Law", "journal", "law", "general", "B", "https://lawpublications.barry.edu/ilsajournal/", "Rexive Curated Journals", "curated"),
    ("Law Society Review", "Law & Society Review", "journal", "law", "general", "A+", "https://onlinelibrary.wiley.com/journal/15405893", "Rexive Curated Journals", "curated", "0023-9216"),
    ("American Journal of Law", "American Journal of Law and Medicine", "journal", "law", "general", "A", "https://www.cambridge.org/core/journals/american-journal-of-law-and-medicine", "Rexive Curated Journals", "curated", "0098-4730"),
    ("IBA", "International Bar Association Annual Conference", "conference", "law", "general", "A+", "https://www.ibanet.org/annual-conference", "Rexive Curated Cross-Field", "curated"),
    ("ASIL", "American Society of International Law Annual Meeting", "conference", "law", "general", "A", "https://www.asil.org/events/annual-meeting", "Rexive Curated Cross-Field", "curated"),
    ("Law & Society", "Law and Society Association Annual Meeting", "conference", "law", "general", "A", "https://www.lawandsociety.org/annual-meeting/", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Business & Economics (~30 additional)
# ─────────────────────────────────────────────
BUSINESS_VENUES = [
    ("JPE", "Journal of Political Economy", "journal", "business_economics", "economics", "A+", "https://www.journals.uchicago.edu/journals/jpe/", "Rexive Curated Journals", "curated", "0022-3808"),
    ("RES", "Review of Economic Studies", "journal", "business_economics", "economics", "A+", "https://academic.oup.com/restud", "Rexive Curated Journals", "curated", "0034-6527"),
    ("JF", "Journal of Finance", "journal", "business_economics", "finance", "A+", "https://afajof.org", "Rexive Curated Journals", "curated", "0022-1082"),
    ("JFE", "Journal of Financial Economics", "journal", "business_economics", "finance", "A+", "https://www.sciencedirect.com/journal/journal-of-financial-economics", "Rexive Curated Journals", "curated", "0304-405X"),
    ("RFS", "Review of Financial Studies", "journal", "business_economics", "finance", "A+", "https://academic.oup.com/rfs", "Rexive Curated Journals", "curated", "0893-9454"),
    ("Strategic Mgmt J", "Strategic Management Journal", "journal", "business_economics", "management", "A+", "https://onlinelibrary.wiley.com/journal/10970266", "Rexive Curated Journals", "curated", "0143-2095"),
    ("AMR", "Academy of Management Review", "journal", "business_economics", "management", "A+", "https://aom.org/research/journals/review", "Rexive Curated Journals", "curated", "0363-7425"),
    ("JAR", "Journal of Accounting Research", "journal", "business_economics", "management", "A+", "https://onlinelibrary.wiley.com/journal/1475679x", "Rexive Curated Journals", "curated", "0021-8456"),
    ("TAR", "Accounting Review", "journal", "business_economics", "management", "A+", "https://aaahq.org/Research/Journals/The-Accounting-Review", "Rexive Curated Journals", "curated", "0001-4826"),
    ("MIS Quarterly", "MIS Quarterly", "journal", "business_economics", "management", "A+", "https://misq.umn.edu", "Rexive Curated Journals", "curated", "0276-7783"),
    ("ICIS", "International Conference on Information Systems", "conference", "business_economics", "management", "A+", "https://icis.aisnet.org", "Rexive Curated Cross-Field", "curated"),
    ("ECIS", "European Conference on Information Systems", "conference", "business_economics", "management", "A", "https://ecis.aisnet.org", "Rexive Curated Cross-Field", "curated"),
    ("AFA", "American Finance Association Annual Meeting", "conference", "business_economics", "finance", "A+", "https://afajof.org/annual-meeting/", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Social Sciences (~30 additional)
# ─────────────────────────────────────────────
SOCIAL_SCIENCES_VENUES = [
    ("Am J Sociology", "American Journal of Sociology", "journal", "social_sciences", "sociology", "A+", "https://www.journals.uchicago.edu/journals/ajs/", "Rexive Curated Journals", "curated", "0002-9602"),
    ("Soc Forces", "Social Forces", "journal", "social_sciences", "sociology", "A+", "https://academic.oup.com/sf", "Rexive Curated Journals", "curated", "0037-7732"),
    ("Soc Problems", "Social Problems", "journal", "social_sciences", "sociology", "A", "https://academic.oup.com/socpro", "Rexive Curated Journals", "curated", "0037-7791"),
    ("APSR", "American Political Science Review", "journal", "social_sciences", "political_science", "A+", "https://www.cambridge.org/core/journals/american-political-science-review", "Rexive Curated Journals", "curated", "0003-0554"),
    ("AJPS", "American Journal of Political Science", "journal", "social_sciences", "political_science", "A+", "https://onlinelibrary.wiley.com/journal/15405907", "Rexive Curated Journals", "curated", "0092-5853"),
    ("J Politics", "Journal of Politics", "journal", "social_sciences", "political_science", "A+", "https://www.journals.uchicago.edu/journals/jop/", "Rexive Curated Journals", "curated", "0022-3816"),
    ("Psych Rev", "Psychological Review", "journal", "social_sciences", "psychology", "A+", "https://www.apa.org/pubs/journals/rev", "Rexive Curated Journals", "curated", "0033-295X"),
    ("J Experimental Psych", "Journal of Experimental Psychology: General", "journal", "social_sciences", "psychology", "A+", "https://www.apa.org/pubs/journals/xge", "Rexive Curated Journals", "curated", "0096-3445"),
    ("Cognition", "Cognition", "journal", "social_sciences", "psychology", "A+", "https://www.sciencedirect.com/journal/cognition", "Rexive Curated Journals", "curated", "0010-0277"),
    ("Econ Geog", "Economic Geography", "journal", "social_sciences", "geography", "A+", "https://onlinelibrary.wiley.com/journal/19448452", "Rexive Curated Journals", "curated", "0013-0095"),
    ("APSA", "American Political Science Association Annual Meeting", "conference", "social_sciences", "political_science", "A+", "https://www.apsanet.org/EVENTS/Annual-Meeting-Overview", "Rexive Curated Cross-Field", "curated"),
    ("SPSP", "Society for Personality and Social Psychology Annual Convention", "conference", "social_sciences", "psychology", "A", "https://spsp.org/convention", "Rexive Curated Cross-Field", "curated"),
    ("ICA", "International Communication Association Annual Conference", "conference", "social_sciences", "sociology", "A", "https://www.icahdq.org/mpage/annualconference", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Humanities & Arts (~25 additional)
# ─────────────────────────────────────────────
HUMANITIES_VENUES = [
    ("PMLA", "PMLA: Publications of the Modern Language Association", "journal", "humanities_arts", "literature", "A+", "https://www.mla.org/Publications/PMLA", "Rexive Curated Journals", "curated", "0030-8129"),
    ("Am Historical Review", "American Historical Review", "journal", "humanities_arts", "history", "A+", "https://academic.oup.com/ahr", "Rexive Curated Journals", "curated", "0002-8762"),
    ("J Modern History", "Journal of Modern History", "journal", "humanities_arts", "history", "A+", "https://www.journals.uchicago.edu/journals/jmh/", "Rexive Curated Journals", "curated", "0022-2801"),
    ("Philosophical Review", "Philosophical Review", "journal", "humanities_arts", "philosophy", "A+", "https://read.dukeupress.edu/the-philosophical-review", "Rexive Curated Journals", "curated", "0031-8108"),
    ("Mind", "Mind", "journal", "humanities_arts", "philosophy", "A+", "https://academic.oup.com/mind", "Rexive Curated Journals", "curated", "0026-4423"),
    ("Ethics", "Ethics", "journal", "humanities_arts", "philosophy", "A+", "https://www.journals.uchicago.edu/journals/et/", "Rexive Curated Journals", "curated", "0014-1704"),
    ("J Philosophy", "Journal of Philosophy", "journal", "humanities_arts", "philosophy", "A+", "https://www.journalofphilosophy.org", "Rexive Curated Journals", "curated", "0022-362X"),
    ("Renaissance Quarterly", "Renaissance Quarterly", "journal", "humanities_arts", "history", "A", "https://www.cambridge.org/core/journals/renaissance-quarterly", "Rexive Curated Journals", "curated", "0034-4338"),
    ("AHA", "American Historical Association Annual Meeting", "conference", "humanities_arts", "history", "A", "https://www.historians.org/annual-meeting", "Rexive Curated Cross-Field", "curated"),
    ("MLA", "Modern Language Association Annual Convention", "conference", "humanities_arts", "literature", "A", "https://www.mla.org/Convention", "Rexive Curated Cross-Field", "curated"),
    ("APA Philosophy", "American Philosophical Association Pacific/Central/Eastern Division", "conference", "humanities_arts", "philosophy", "A", "https://www.apaonline.org/events/event_list.asp", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Education (~20 additional)
# ─────────────────────────────────────────────
EDUCATION_VENUES = [
    ("Am Educ Res J", "American Educational Research Journal", "journal", "education", "general", "A+", "https://journals.sagepub.com/home/aerj", "Rexive Curated Journals", "curated", "0002-8312"),
    ("Rev Educational Res", "Review of Educational Research", "journal", "education", "general", "A+", "https://journals.sagepub.com/home/rer", "Rexive Curated Journals", "curated", "0034-6543"),
    ("J Research Science Teaching", "Journal of Research in Science Teaching", "journal", "education", "general", "A+", "https://onlinelibrary.wiley.com/journal/10982736", "Rexive Curated Journals", "curated", "0022-4308"),
    ("Computers Education", "Computers & Education", "journal", "education", "general", "A+", "https://www.sciencedirect.com/journal/computers-and-education", "Rexive Curated Journals", "curated", "0360-1315"),
    ("Educ Technology Res", "Educational Technology Research and Development", "journal", "education", "general", "A", "https://link.springer.com/journal/11423", "Rexive Curated Journals", "curated", "1042-1629"),
    ("Int J STEM Education", "International Journal of STEM Education", "journal", "education", "general", "A", "https://stemeducationjournal.springeropen.com", "Rexive Curated Journals", "curated", "2196-7822"),
    ("LAK", "International Learning Analytics and Knowledge Conference", "conference", "education", "general", "A", "https://www.solaresearch.org/events/lak/", "Rexive Curated Cross-Field", "curated"),
    ("EDM", "International Conference on Educational Data Mining", "conference", "education", "general", "A", "https://educationaldatamining.org", "Rexive Curated Cross-Field", "curated"),
    ("SIGCSE", "ACM Technical Symposium on Computer Science Education", "conference", "education", "general", "A", "https://sigcse.org", "Rexive Curated Cross-Field", "curated"),
    ("ICER", "ACM International Computing Education Research Conference", "conference", "education", "general", "A", "https://icer.acm.org", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Environmental & Earth Sciences (~20 additional)
# ─────────────────────────────────────────────
ENVIRONMENTAL_VENUES = [
    ("Nat Climate Change", "Nature Climate Change", "journal", "environmental_earth", "climate", "A+", "https://www.nature.com/nclimate/", "Rexive Curated Journals", "verified", "1758-678X"),
    ("Nat Geoscience", "Nature Geoscience", "journal", "environmental_earth", "earth", "A+", "https://www.nature.com/ngeo/", "Rexive Curated Journals", "verified", "1752-0894"),
    ("Global Change Biology", "Global Change Biology", "journal", "environmental_earth", "ecology_env", "A+", "https://onlinelibrary.wiley.com/journal/13652486", "Rexive Curated Journals", "verified", "1354-1013"),
    ("Geophysical Research Lett", "Geophysical Research Letters", "journal", "environmental_earth", "earth", "A+", "https://agupubs.onlinelibrary.wiley.com/journal/19448007", "Rexive Curated Journals", "verified", "0094-8276"),
    ("J Geophysical Research", "Journal of Geophysical Research: Atmospheres", "journal", "environmental_earth", "climate", "A+", "https://agupubs.onlinelibrary.wiley.com/journal/21698996", "Rexive Curated Journals", "verified", "2169-897X"),
    ("Clim Dynamics", "Climate Dynamics", "journal", "environmental_earth", "climate", "A+", "https://link.springer.com/journal/382", "Rexive Curated Journals", "verified", "0930-7575"),
    ("Environ Sci Tech", "Environmental Science & Technology", "journal", "environmental_earth", "ecology_env", "A+", "https://pubs.acs.org/journal/esthag", "Rexive Curated Journals", "verified", "0013-936X"),
    ("Glob Environ Change", "Global Environmental Change", "journal", "environmental_earth", "ecology_env", "A+", "https://www.sciencedirect.com/journal/global-environmental-change", "Rexive Curated Journals", "verified", "0959-3780"),
    ("EGU General Assembly", "European Geosciences Union General Assembly", "conference", "environmental_earth", "earth", "A+", "https://www.egu.eu/meetings/general-assembly/", "Rexive Curated Cross-Field", "curated"),
    ("IUGG", "International Union of Geodesy and Geophysics General Assembly", "conference", "environmental_earth", "earth", "A", "https://www.iugg.org/assemblies/", "Rexive Curated Cross-Field", "curated"),
]

# ─────────────────────────────────────────────
# Management & Logistics (~20 additional)
# ─────────────────────────────────────────────
MANAGEMENT_VENUES = [
    ("Oper Res", "Operations Research", "journal", "management_logistics", "operations", "A+", "https://pubsonline.informs.org/journal/opre", "Rexive Curated Journals", "curated", "0030-364X"),
    ("Mgmt Sci", "Management Science", "journal", "management_logistics", "operations", "A+", "https://pubsonline.informs.org/journal/mnsc", "Rexive Curated Journals", "curated", "0025-1909"),
    ("Manufacturing Service Oper Mgmt", "Manufacturing & Service Operations Management", "journal", "management_logistics", "supply_chain", "A+", "https://pubsonline.informs.org/journal/msom", "Rexive Curated Journals", "curated", "1523-4614"),
    ("J Operations Mgmt", "Journal of Operations Management", "journal", "management_logistics", "operations", "A+", "https://onlinelibrary.wiley.com/journal/18731317", "Rexive Curated Journals", "curated", "0272-6963"),
    ("Eur J Oper Res", "European Journal of Operational Research", "journal", "management_logistics", "operations", "A+", "https://www.sciencedirect.com/journal/european-journal-of-operational-research", "Rexive Curated Journals", "curated", "0377-2217"),
    ("Int J Production Econ", "International Journal of Production Economics", "journal", "management_logistics", "supply_chain", "A+", "https://www.sciencedirect.com/journal/international-journal-of-production-economics", "Rexive Curated Journals", "curated", "0925-5273"),
    ("Supply Chain Mgmt Int J", "Supply Chain Management: An International Journal", "journal", "management_logistics", "supply_chain", "A", "https://www.emeraldgrouppublishing.com/journal/scm", "Rexive Curated Journals", "curated", "1359-8546"),
    ("POMS", "Production and Operations Management Society Annual Conference", "conference", "management_logistics", "operations", "A+", "https://poms.org/conferences/", "Rexive Curated Cross-Field", "curated"),
    ("TRISTAN", "Triennial Symposium on Transportation Analysis", "conference", "management_logistics", "supply_chain", "A", "https://www.tristan.eu.org", "Rexive Curated Cross-Field", "curated"),
]


ALL_DOMAIN_VENUES: dict[str, list[tuple]] = {
    "medicine": MEDICINE_VENUES,
    "life_sciences": LIFE_SCIENCES_VENUES,
    "physical_sciences": PHYSICAL_SCIENCES_VENUES,
    "law": LAW_VENUES,
    "business_economics": BUSINESS_VENUES,
    "social_sciences": SOCIAL_SCIENCES_VENUES,
    "humanities_arts": HUMANITIES_VENUES,
    "education": EDUCATION_VENUES,
    "environmental_earth": ENVIRONMENTAL_VENUES,
    "management_logistics": MANAGEMENT_VENUES,
}


def load_catalog() -> list[dict]:
    with CATALOG_PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save_catalog(rows: list[dict]) -> None:
    with CATALOG_PATH.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CATALOG_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def append_log(entries: list[dict]) -> None:
    exists = LOG_PATH.exists() and LOG_PATH.stat().st_size > 0
    with LOG_PATH.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ENRICHMENT_FIELDS)
        if not exists:
            w.writeheader()
        w.writerows(entries)


QUALITY_ORDER = {"verified": 0, "curated": 1, "indexed": 2, "low_confidence": 3}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain", help="Only expand a specific domain slug")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    rows = load_catalog()
    seen_keys: set[str] = {r["venue_key"] for r in rows}
    # Also track by normalized acronym
    seen_acr: set[str] = {re.sub(r"[^A-Za-z0-9]", "", r["acronym"]).upper() for r in rows}

    log_entries: list[dict] = []
    added_count = 0
    new_rows: list[dict] = []

    domains_to_run = [args.domain] if args.domain else list(ALL_DOMAIN_VENUES.keys())

    for domain in domains_to_run:
        venues = ALL_DOMAIN_VENUES.get(domain, [])
        domain_added = 0
        for entry in venues:
            # entry: (acronym, full_name, type, domain, subfield, rank_tier, website, source, sq, [issn])
            acronym = entry[0]
            full_name = entry[1]
            venue_type = entry[2]
            dom = entry[3]
            subfield = entry[4]
            rank_tier = entry[5]
            website = entry[6]
            source = entry[7]
            sq = entry[8]
            issn = entry[9] if len(entry) > 9 else ""

            na = re.sub(r"[^A-Za-z0-9]", "", acronym).upper()
            if na in seen_acr:
                continue

            row = make_row(acronym, full_name, venue_type, dom, subfield, rank_tier,
                           website, source, sq, issn)
            # Resolve key collision
            base_vk = row["venue_key"]
            vk = base_vk
            suffix = 2
            while vk in seen_keys:
                vk = f"{base_vk}-{suffix}"
                suffix += 1
            row["venue_key"] = vk

            seen_keys.add(vk)
            seen_acr.add(na)
            new_rows.append(row)
            domain_added += 1
            added_count += 1
            log_entries.append({
                "venue_key": vk, "action": "domain_expand",
                "field_changed": "venue_key", "old_value": "",
                "new_value": vk, "note": f"added from domain={dom}",
            })

        print(f"  {domain}: +{domain_added}")

    all_rows = rows + new_rows
    all_rows.sort(key=lambda r: (r["domain"], r["acronym"].upper()))

    if not args.dry_run:
        save_catalog(all_rows)
        if log_entries:
            append_log(log_entries)
        print(f"\nAdded {added_count} new rows. Total: {len(all_rows)}")
    else:
        print(f"\nDry-run: would add {added_count} rows.")

    # Domain distribution after expansion
    domain_counts: dict[str, int] = {}
    for r in all_rows:
        d = r["domain"]
        domain_counts[d] = domain_counts.get(d, 0) + 1
    total = len(all_rows)
    print("\nDomain distribution after expansion:")
    for d, c in sorted(domain_counts.items(), key=lambda x: -x[1]):
        pct = 100 * c / total if total else 0
        print(f"  {c:4d} ({pct:4.1f}%)  {d}")
    cs = domain_counts.get("computer_science", 0)
    print(f"\nCS share: {100*cs/total:.1f}% (target <=35%)")


if __name__ == "__main__":
    main()
