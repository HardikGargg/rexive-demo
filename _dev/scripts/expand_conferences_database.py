"""Expand conferences_database.csv with missing venues from ccf-deadlines and curated cross-field lists."""

from __future__ import annotations

import csv
import json
import re
import urllib.request
from io import StringIO
from pathlib import Path

try:
    import yaml
except ImportError:
    raise SystemExit("PyYAML required: pip install pyyaml")

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
CSV_PATH = ROOT / "conferences_database.csv"
GLOBAL_DATA_PATH = ROOT / "scripts" / "data" / "global_field_venues.csv"

CCF_SUB_TO_CAT = {
    "AI": "Computer Science - Artificial Intelligence & ML",
    "CG": "Computer Science - Computer Vision & Graphics",
    "CT": "Computer Science - Theoretical & Algorithms",
    "DB": "Computer Science - Databases & Information Systems",
    "DS": "Computer Science - Databases & Information Systems",
    "HI": "Computer Science - Human-Computer Interaction",
    "MX": "Computer Science - General / Other",
    "NW": "Computer Science - Systems & Networking",
    "SC": "Computer Science - Security & Cryptography",
    "SE": "Computer Science - Software Engineering & Programming",
}

RANK_MAP = {"A*": "A+", "A": "A", "B": "B", "C": "C", "N": "N/A"}

FIELDS = [
    "Acronym",
    "Title",
    "Link",
    "Location",
    "Date",
    "Source",
    "Accessibility",
    "Category",
]


def fetch_json(url: str) -> list | dict:
    req = urllib.request.Request(url, headers={"User-Agent": "rexive-venue-expander/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "rexive-venue-expander/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode()


def norm_acronym(acr: str) -> str:
    return re.sub(r"\s+", "", acr.strip().upper())


def make_row(
    acronym: str,
    title: str,
    link: str,
    category: str,
    source: str,
    rank_label: str | None = None,
    location: str = "International / Varies",
    date: str = "Annual",
) -> dict[str, str]:
    full_title = title
    if rank_label and f"(Rank {rank_label})" not in title and "(Rank " not in title:
        full_title = f"{title} (Rank {rank_label})"
    return {
        "Acronym": acronym,
        "Title": full_title,
        "Link": link or "https://dblp.org",
        "Location": location,
        "Date": date,
        "Source": source,
        "Accessibility": "Accessible to Indians (highly ranked international peer-reviewed venues with open submission)",
        "Category": category,
    }


def load_existing() -> tuple[list[dict[str, str]], set[str]]:
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    acronyms = {norm_acronym(r["Acronym"]) for r in rows if r["Acronym"] != "N/A"}
    return rows, acronyms


def from_ccf_deadlines(seen: set[str]) -> list[dict[str, str]]:
    added: list[dict[str, str]] = []
    subs = list(CCF_SUB_TO_CAT.keys())
    for sub in subs:
        api = f"https://api.github.com/repos/ccfddl/ccf-deadlines/contents/conference/{sub}"
        files = fetch_json(api)
        for fi in files:
            name = fi.get("name", "")
            if not (name.endswith(".yml") or name.endswith(".yaml")):
                continue
            raw = fetch_text(fi["download_url"])
            items = yaml.safe_load(raw) or []
            if isinstance(items, dict):
                items = [items]
            for it in items:
                title_short = (it.get("title") or "").strip()
                if not title_short:
                    continue
                acr = norm_acronym(title_short)
                if acr in seen:
                    continue
                rank = it.get("rank") or {}
                core = rank.get("core") if isinstance(rank, dict) else None
                ccf = rank.get("ccf") if isinstance(rank, dict) else None
                rank_label = RANK_MAP.get(core or ccf or "N/A", core or ccf or "N/A")
                desc = it.get("description") or title_short
                confs = it.get("confs") or []
                link = confs[-1].get("link") if confs else ""
                dblp = it.get("dblp") or ""
                if not link and dblp:
                    link = f"https://dblp.org/db/conf/{dblp}"
                added.append(
                    make_row(
                        acronym=title_short,
                        title=desc,
                        link=link,
                        category=CCF_SUB_TO_CAT[sub],
                        source="CCF-Deadlines",
                        rank_label=rank_label,
                    )
                )
                seen.add(acr)
    return added


def curated_missing_cs(seen: set[str]) -> list[dict[str, str]]:
    """High-impact CS venues often absent from IIT list."""
    entries = [
        ("NeurIPS", "Neural Information Processing Systems", "https://neurips.cc", "Computer Science - Artificial Intelligence & ML", "A+"),
        ("ICLR", "International Conference on Learning Representations", "https://iclr.cc", "Computer Science - Artificial Intelligence & ML", "A+"),
        ("AISTATS", "International Conference on Artificial Intelligence and Statistics", "https://aistats.org", "Computer Science - Artificial Intelligence & ML", "B"),
        ("CoRL", "Conference on Robot Learning", "https://www.corl.org", "Computer Science - Artificial Intelligence & ML", "B"),
        ("MICCAI", "Medical Image Computing and Computer Assisted Intervention", "https://miccai.org", "Medicine & Health Sciences", "A"),
        ("ISBI", "IEEE International Symposium on Biomedical Imaging", "https://biomedicalimaging.org", "Medicine & Health Sciences", "B"),
        ("RECOMB", "Research in Computational Molecular Biology", "https://recomb.org", "Life Sciences & Biology", "A"),
        ("ISMB", "Intelligent Systems for Molecular Biology", "https://www.iscb.org", "Life Sciences & Biology", "A"),
        ("PSB", "Pacific Symposium on Biocomputing", "https://psb.stanford.edu", "Life Sciences & Biology", "B"),
        ("AMIA", "American Medical Informatics Association Annual Symposium", "https://amia.org", "Medicine & Health Sciences", "A"),
        ("KDD", "ACM SIGKDD Conference on Knowledge Discovery and Data Mining", "https://kdd.org", "Computer Science - Databases & Information Systems", "A+"),
        ("USENIX Security", "USENIX Security Symposium", "https://www.usenix.org/conference/usenixsecurity", "Computer Science - Security & Cryptography", "A+"),
        ("IEEE S&P", "IEEE Symposium on Security and Privacy", "https://www.ieee-security.org", "Computer Science - Security & Cryptography", "A+"),
        ("NDSS", "Network and Distributed System Security Symposium", "https://www.ndss-symposium.org", "Computer Science - Security & Cryptography", "A+"),
        ("EuroSys", "European Conference on Computer Systems", "https://www.eurosys.org", "Computer Science - Systems & Networking", "A"),
        ("ATC", "USENIX Annual Technical Conference", "https://www.usenix.org/conference/atc", "Computer Science - Systems & Networking", "A"),
        ("SoCC", "ACM Symposium on Cloud Computing", "https://acmsocc.org", "Computer Science - Systems & Networking", "A"),
        ("SIGCOMM", "ACM Special Interest Group on Data Communication", "https://conferences.sigcomm.org", "Computer Science - Systems & Networking", "A+"),
        ("MICRO", "IEEE/ACM International Symposium on Microarchitecture", "https://www.microarch.org", "Computer Science - Systems & Networking", "A+"),
        ("ISCA", "International Symposium on Computer Architecture", "https://iscaconf.org", "Computer Science - Systems & Networking", "A+"),
        ("WACV", "IEEE/CVF Winter Conference on Applications of Computer Vision", "https://wacv.thecvf.com", "Computer Science - Computer Vision & Graphics", "B"),
        ("BMVC", "British Machine Vision Conference", "https://bmvc2022.org", "Computer Science - Computer Vision & Graphics", "B"),
        ("NAACL", "North American Chapter of the Association for Computational Linguistics", "https://naacl.org", "Computer Science - Artificial Intelligence & ML", "A"),
        ("EACL", "European Chapter of the Association for Computational Linguistics", "https://eacl.org", "Computer Science - Artificial Intelligence & ML", "B"),
        ("RecSys", "ACM Conference on Recommender Systems", "https://recsys.acm.org", "Computer Science - Databases & Information Systems", "B"),
        ("CIKM", "ACM International Conference on Information and Knowledge Management", "https://cikm.acm.org", "Computer Science - Databases & Information Systems", "A"),
        ("WSDM", "ACM International Conference on Web Search and Data Mining", "https://www.wsdm-conference.org", "Computer Science - Databases & Information Systems", "A"),
        ("ECIR", "European Conference on Information Retrieval", "https://ecir2024.org", "Computer Science - Databases & Information Systems", "B"),
        ("PODS", "ACM Symposium on Principles of Database Systems", "https://sigmod.org/pods-home", "Computer Science - Databases & Information Systems", "A"),
        ("CSCW", "ACM Conference on Computer-Supported Cooperative Work and Social Computing", "https://cscw.acm.org", "Computer Science - Human-Computer Interaction", "A"),
        ("UIST", "ACM Symposium on User Interface Software and Technology", "https://uist.acm.org", "Computer Science - Human-Computer Interaction", "A+"),
        ("LICS", "Logic in Computer Science", "https://lics.siglog.org", "Computer Science - Theoretical & Algorithms", "A"),
        ("ICALP", "International Colloquium on Automata, Languages, and Programming", "https://icalp2024.irif.fr", "Computer Science - Theoretical & Algorithms", "A"),
        ("ASE", "Automated Software Engineering", "https://ase-conferences.org", "Computer Science - Software Engineering & Programming", "A"),
        ("ISSTA", "International Symposium on Software Testing and Analysis", "https://issta.org", "Computer Science - Software Engineering & Programming", "A"),
        ("ECOOP", "European Conference on Object-Oriented Programming", "https://ecoop.org", "Computer Science - Software Engineering & Programming", "A"),
        ("SIGGRAPH Asia", "ACM SIGGRAPH Asia", "https://sa2024.siggraph.org", "Computer Science - Computer Vision & Graphics", "A"),
        ("IEEE VIS", "IEEE Visualization Conference", "https://ieeevis.org", "Computer Science - Computer Vision & Graphics", "A"),
        ("ASIACRYPT", "International Conference on the Theory and Application of Cryptology and Information Security", "https://asiacrypt.iacr.org", "Computer Science - Security & Cryptography", "A+"),
    ]
    added = []
    for acr, title, link, cat, rank in entries:
        key = norm_acronym(acr)
        if key in seen:
            continue
        added.append(make_row(acr, title, link, cat, "Rexive Curated CS", rank))
        seen.add(key)
    return added


def curated_journals(seen: set[str]) -> list[dict[str, str]]:
    entries = [
        # CS / AI / ML
        ("JMLR", "Journal of Machine Learning Research", "https://jmlr.org", "Computer Science - Artificial Intelligence & ML", "A+"),
        ("TPAMI", "IEEE Transactions on Pattern Analysis and Machine Intelligence", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=34", "Computer Science - Artificial Intelligence & ML", "A+"),
        ("TNNLS", "IEEE Transactions on Neural Networks and Learning Systems", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=5962385", "Computer Science - Artificial Intelligence & ML", "A"),
        ("MLJ", "Machine Learning", "https://link.springer.com/journal/10994", "Computer Science - Artificial Intelligence & ML", "A"),
        ("AIJ", "Artificial Intelligence", "https://www.sciencedirect.com/journal/artificial-intelligence", "Computer Science - Artificial Intelligence & ML", "A"),
        ("Nature MI", "Nature Machine Intelligence", "https://www.nature.com/natmachintell/", "Computer Science - Artificial Intelligence & ML", "A+"),
        ("TKDE", "IEEE Transactions on Knowledge and Data Engineering", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=69", "Computer Science - Databases & Information Systems", "A+"),
        ("TOIS", "ACM Transactions on Information Systems", "https://dl.acm.org/journal/tois", "Computer Science - Databases & Information Systems", "A"),
        ("TODS", "ACM Transactions on Database Systems", "https://dl.acm.org/journal/tods", "Computer Science - Databases & Information Systems", "A+"),
        ("VLDBJ", "The VLDB Journal", "https://link.springer.com/journal/778", "Computer Science - Databases & Information Systems", "A"),
        ("TACL", "Transactions of the Association for Computational Linguistics", "https://transacl.org", "Computer Science - Artificial Intelligence & ML", "A"),
        ("CL", "Computational Linguistics", "https://direct.mit.edu/coli", "Computer Science - Artificial Intelligence & ML", "A"),
        ("TOCHI", "ACM Transactions on Computer-Human Interaction", "https://dl.acm.org/journal/tochi", "Computer Science - Human-Computer Interaction", "A"),
        ("JACM", "Journal of the ACM", "https://dl.acm.org/journal/jacm", "Computer Science - Theoretical & Algorithms", "A+"),
        ("SICOMP", "SIAM Journal on Computing", "https://epubs.siam.org/journal/smjcat", "Computer Science - Theoretical & Algorithms", "A+"),
        ("Algorithmica", "Algorithmica", "https://link.springer.com/journal/453", "Computer Science - Theoretical & Algorithms", "A"),
        ("TSE", "IEEE Transactions on Software Engineering", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=32", "Computer Science - Software Engineering & Programming", "A+"),
        ("TOSEM", "ACM Transactions on Software Engineering and Methodology", "https://dl.acm.org/journal/tosem", "Computer Science - Software Engineering & Programming", "A"),
        ("TOPLAS", "ACM Transactions on Programming Languages and Systems", "https://dl.acm.org/journal/toplas", "Computer Science - Software Engineering & Programming", "A"),
        ("TOG", "ACM Transactions on Graphics", "https://dl.acm.org/journal/tog", "Computer Science - Computer Vision & Graphics", "A+"),
        ("TVCG", "IEEE Transactions on Visualization and Computer Graphics", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=2945", "Computer Science - Computer Vision & Graphics", "A"),
        ("IJCV", "International Journal of Computer Vision", "https://link.springer.com/journal/11263", "Computer Science - Computer Vision & Graphics", "A+"),
        ("TIFS", "IEEE Transactions on Information Forensics and Security", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=10206", "Computer Science - Security & Cryptography", "A"),
        ("TOPS", "ACM Transactions on Privacy and Security", "https://dl.acm.org/journal/tops", "Computer Science - Security & Cryptography", "A"),
        ("ToN", "IEEE/ACM Transactions on Networking", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=90", "Computer Science - Systems & Networking", "A"),
        ("ToC", "IEEE Transactions on Computers", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=12", "Computer Science - Systems & Networking", "A"),
        ("RA-L", "IEEE Robotics and Automation Letters", "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=7083361", "Engineering & Technology", "A"),
        ("IJRR", "International Journal of Robotics Research", "https://journals.sagepub.com/home/ijr", "Engineering & Technology", "A+"),
        # Medicine & health
        ("NEJM", "New England Journal of Medicine", "https://www.nejm.org", "Medicine & Health Sciences", "A+"),
        ("Lancet", "The Lancet", "https://www.thelancet.com", "Medicine & Health Sciences", "A+"),
        ("JAMA", "Journal of the American Medical Association", "https://jamanetwork.com/journals/jama", "Medicine & Health Sciences", "A+"),
        ("BMJ", "British Medical Journal", "https://www.bmj.com", "Medicine & Health Sciences", "A+"),
        ("Nature Medicine", "Nature Medicine", "https://www.nature.com/nm/", "Medicine & Health Sciences", "A+"),
        ("Cell", "Cell", "https://www.cell.com/cell/home", "Life Sciences & Biology", "A+"),
        ("Nature", "Nature", "https://www.nature.com/nature/", "Multidisciplinary", "A+"),
        ("Science", "Science", "https://www.science.org/journal/science", "Multidisciplinary", "A+"),
        ("PNAS", "Proceedings of the National Academy of Sciences", "https://www.pnas.org", "Multidisciplinary", "A+"),
        ("PLOS ONE", "PLOS ONE", "https://journals.plos.org/plosone/", "Multidisciplinary", "B"),
        ("Scientific Reports", "Scientific Reports", "https://www.nature.com/srep/", "Multidisciplinary", "B"),
        # Physical sciences
        ("Physical Review Letters", "Physical Review Letters", "https://journals.aps.org/prl/", "Physical Sciences & Mathematics", "A+"),
        ("JACS", "Journal of the American Chemical Society", "https://pubs.acs.org/journal/jacsat", "Physical Sciences & Mathematics", "A+"),
        ("Angewandte Chemie", "Angewandte Chemie International Edition", "https://onlinelibrary.wiley.com/journal/15213773", "Physical Sciences & Mathematics", "A+"),
        # Business & economics
        ("AER", "American Economic Review", "https://www.aeaweb.org/journals/aer", "Business & Economics", "A+"),
        ("QJE", "Quarterly Journal of Economics", "https://academic.oup.com/qje", "Business & Economics", "A+"),
        ("Journal of Finance", "Journal of Finance", "https://afajof.org", "Business & Economics", "A+"),
        ("Management Science", "Management Science", "https://pubsonline.informs.org/journal/mnsc", "Business & Economics", "A+"),
        ("AMJ", "Academy of Management Journal", "https://aom.org/research/journals/journal", "Business & Economics", "A+"),
        # Social sciences
        ("American Sociological Review", "American Sociological Review", "https://journals.sagepub.com/home/asr", "Social Sciences & Humanities", "A+"),
        ("American Political Science Review", "American Political Science Review", "https://www.cambridge.org/core/journals/american-political-science-review", "Social Sciences & Humanities", "A+"),
        ("Psychological Science", "Psychological Science", "https://journals.sagepub.com/home/pss", "Social Sciences & Humanities", "A"),
        # Law
        ("Harvard Law Review", "Harvard Law Review", "https://harvardlawreview.org", "Law & Legal Studies", "A+"),
        ("Yale Law Journal", "Yale Law Journal", "https://www.yalelawjournal.org", "Law & Legal Studies", "A+"),
    ]
    added = []
    for acr, title, link, cat, rank in entries:
        key = norm_acronym(acr)
        if key in seen:
            continue
        full = f"{title} (Journal, Rank {rank})"
        added.append(
            {
                **make_row(acr, full, link, cat, "Rexive Curated Journals", rank),
            }
        )
        seen.add(key)
    return added


def curated_cross_field_conferences(seen: set[str]) -> list[dict[str, str]]:
    entries = [
        # Medicine
        ("ASH", "American Society of Hematology Annual Meeting", "https://www.hematology.org/meetings/annual-meeting", "Medicine & Health Sciences", "A+"),
        ("AACR", "American Association for Cancer Research Annual Meeting", "https://www.aacr.org/meeting/aacr-annual-meeting-2025/", "Medicine & Health Sciences", "A+"),
        ("ESC", "European Society of Cardiology Congress", "https://www.escardio.org/Congresses", "Medicine & Health Sciences", "A+"),
        ("RSNA", "Radiological Society of North America Annual Meeting", "https://www.rsna.org", "Medicine & Health Sciences", "A+"),
        # Biology / life sciences
        ("Gordon Research Conferences", "Gordon Research Conferences", "https://www.grc.org", "Life Sciences & Biology", "A"),
        ("Cold Spring Harbor", "Cold Spring Harbor Laboratory Meetings", "https://meetings.cshl.edu", "Life Sciences & Biology", "A+"),
        # Physics
        ("APS March Meeting", "American Physical Society March Meeting", "https://march.aps.org", "Physical Sciences & Mathematics", "A+"),
        ("APS April Meeting", "American Physical Society April Meeting", "https://april.aps.org", "Physical Sciences & Mathematics", "A"),
        # Chemistry
        ("ACS National Meeting", "American Chemical Society National Meeting", "https://www.acs.org/meetings.html", "Physical Sciences & Mathematics", "A+"),
        # Economics
        ("ASSA", "Allied Social Science Associations Annual Meeting", "https://www.aeaweb.org/conference", "Business & Economics", "A+"),
        ("NBER", "NBER Summer Institute", "https://www.nber.org/conferences", "Business & Economics", "A"),
        # Management
        ("AOM", "Academy of Management Annual Meeting", "https://aom.org/events/annual-meeting", "Business & Economics", "A+"),
        ("INFORMS", "INFORMS Annual Meeting", "https://www.informs.org/Meetings-Conferences", "Management & Logistics", "A+"),
        # Social sciences
        ("ASA", "American Sociological Association Annual Meeting", "https://www.asanet.org/annual-meeting", "Social Sciences & Humanities", "A"),
        ("APA", "American Psychological Association Convention", "https://convention.apa.org", "Social Sciences & Humanities", "A"),
        ("AAG", "American Association of Geographers Annual Meeting", "https://www.aag.org", "Social Sciences & Humanities", "A"),
        # Law
        ("AALS", "Association of American Law Schools Annual Meeting", "https://www.aals.org", "Law & Legal Studies", "A"),
        # Engineering (non-CS)
        ("IEEE IEDM", "IEEE International Electron Devices Meeting", "https://ieee-iedm.org", "Engineering & Technology", "A+"),
        ("IEEE ISSCC", "IEEE International Solid-State Circuits Conference", "https://isscc.org", "Engineering & Technology", "A+"),
        ("IEEE EMBC", "IEEE Engineering in Medicine and Biology Conference", "https://embc.embs.org", "Engineering & Technology", "A"),
        # Environmental / earth
        ("AGU Fall Meeting", "American Geophysical Union Fall Meeting", "https://www.agu.org/fall-meeting", "Environmental & Earth Sciences", "A+"),
        ("EGU", "European Geosciences Union General Assembly", "https://www.egu.eu/ga/", "Environmental & Earth Sciences", "A+"),
        # Agriculture
        ("ASA-CSSA-SSSA", "Tri-Society Annual Meeting (Agronomy/Crop/Soil)", "https://www.acsmeetings.org", "Agriculture & Food Sciences", "A"),
        # Education
        ("AERA", "American Educational Research Association Annual Meeting", "https://www.aera.net/Events-Meetings/Annual-Meeting", "Education", "A+"),
        # Arts & humanities
        ("MLA", "Modern Language Association Annual Convention", "https://www.mla.org/Convention", "Arts & Humanities", "A"),
        ("AHA", "American Historical Association Annual Meeting", "https://www.historians.org/annual-meeting", "Arts & Humanities", "A"),
    ]
    added = []
    for acr, title, link, cat, rank in entries:
        key = norm_acronym(acr)
        if key in seen:
            continue
        added.append(make_row(acr, title, link, cat, "Rexive Curated Cross-Field", rank))
        seen.add(key)
    return added


def from_global_data_file(seen: set[str]) -> list[dict[str, str]]:
    if not GLOBAL_DATA_PATH.exists():
        return []
    added: list[dict[str, str]] = []
    with GLOBAL_DATA_PATH.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            acr = row["acronym"].strip()
            key = norm_acronym(acr)
            if key in seen:
                continue
            kind = row.get("kind", "conference")
            title = row["title"].strip()
            rank = row.get("rank", "N/A")
            if kind == "journal" and "(Journal" not in title:
                title = f"{title} (Journal, Rank {rank})"
            elif kind == "conference" and "(Rank " not in title:
                title = f"{title} (Rank {rank})"
            added.append(
                make_row(
                    acronym=acr,
                    title=title,
                    link=row["link"].strip(),
                    category=row["category"].strip(),
                    source="Rexive Global Field Catalog",
                    rank_label=None,
                )
            )
            seen.add(key)
    return added


def main() -> None:
    rows, seen = load_existing()
    before = len(rows)

    additions: list[dict[str, str]] = []
    for fn in (
        from_ccf_deadlines,
        curated_missing_cs,
        curated_journals,
        curated_cross_field_conferences,
        from_global_data_file,
    ):
        try:
            batch = fn(seen)
            additions.extend(batch)
            print(f"{fn.__name__}: +{len(batch)}")
        except Exception as exc:
            print(f"{fn.__name__}: FAILED {exc}")

    rows.extend(additions)
    rows.sort(key=lambda r: (r["Category"], r["Acronym"].upper()))

    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Done: {before} -> {len(rows)} (+{len(rows)-before})")


if __name__ == "__main__":
    main()
