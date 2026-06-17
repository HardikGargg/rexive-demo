"""Phase 3: Build data/venues/aliases.csv from seed list + auto-generated variants.

Seeds include the top-100 most-searched venue name collisions.
Auto-generated variants:
  - acronym without punctuation/spaces (IEEE S&P -> IEEESP)
  - lowercase variant
  - common expansions of acronym initials
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
CATALOG_PATH = ROOT / "data" / "venues" / "catalog.csv"
ALIASES_PATH = ROOT / "data" / "venues" / "aliases.csv"

ALIASES_FIELDS = ["venue_key", "alias", "normalized_alias"]

# venue_key: [list of alias strings]
ALIAS_SEEDS: dict[str, list[str]] = {
    # CS – AI/ML
    "neurips": ["NIPS", "Neural Information Processing Systems", "NeurIPS 2024"],
    "iclr": ["International Conference on Learning Representations"],
    "icml": ["International Conference on Machine Learning"],
    "aaai": ["AAAI Conference on Artificial Intelligence", "AAAI-24"],
    "ijcai": ["International Joint Conference on Artificial Intelligence"],
    "aistats": ["Artificial Intelligence and Statistics"],
    "acl": ["Association for Computational Linguistics"],
    "emnlp": ["Empirical Methods in Natural Language Processing"],
    "naacl": ["North American Chapter ACL", "North American ACL"],
    "corl": ["Conference on Robot Learning"],
    # CS – Vision
    "cvpr": ["Computer Vision and Pattern Recognition", "IEEE CVPR"],
    "iccv": ["International Conference on Computer Vision", "IEEE ICCV"],
    "eccv": ["European Conference on Computer Vision"],
    "wacv": ["Winter Conference Applications Computer Vision"],
    "siggraph": ["ACM SIGGRAPH"],
    "siggraph-asia": ["ACM SIGGRAPH Asia", "SIGGRAPH Asia"],
    # CS – Systems/Networking
    "sosp": ["Symposium on Operating Systems Principles"],
    "osdi": ["USENIX Symposium on Operating Systems Design"],
    "nsdi": ["Networked Systems Design and Implementation"],
    "sigcomm": ["ACM SIGCOMM", "Special Interest Group Data Communication"],
    "mobicom": ["ACM MobiCom", "Mobile Computing Networking"],
    "infocom": ["IEEE INFOCOM"],
    "eurosys": ["European Conference Computer Systems"],
    "isca": ["International Symposium Computer Architecture"],
    "micro": ["IEEE/ACM Microarchitecture"],
    "hpca": ["High Performance Computer Architecture"],
    "atc": ["USENIX Annual Technical Conference", "USENIX ATC"],
    # CS – Security
    "ccs": ["ACM CCS", "ACM Conference Computer Communications Security"],
    "usenix-security": ["USENIX Security Symposium", "USENIX Security"],
    "ndss": ["Network Distributed System Security"],
    "ieee-sp": ["IEEE S&P", "IEEE Symposium Security Privacy", "Oakland"],
    "asiacrypt": ["International Conference Theory Application Cryptology"],
    "crypto": ["CRYPTO", "International Cryptology Conference"],
    "eurocrypt": ["EUROCRYPT"],
    # CS – Databases/IR
    "sigmod": ["ACM SIGMOD", "Special Interest Group Management Data"],
    "vldb": ["Very Large Data Bases", "International Conference Very Large Databases"],
    "icde": ["International Conference Data Engineering"],
    "kdd": ["ACM KDD", "Knowledge Discovery Data Mining", "SIGKDD"],
    "sigir": ["ACM SIGIR", "Special Interest Group Information Retrieval"],
    "www": ["The Web Conference", "World Wide Web Conference"],
    "wsdm": ["Web Search Data Mining"],
    "cikm": ["Information Knowledge Management"],
    "pods": ["Principles Database Systems"],
    # CS – HCI
    "chi": ["ACM CHI", "Conference Human Factors Computing Systems"],
    "uist": ["User Interface Software Technology"],
    "cscw": ["Computer-Supported Cooperative Work Social Computing"],
    # CS – SE
    "icse": ["International Conference Software Engineering"],
    "fse": ["Foundations Software Engineering", "ESEC/FSE"],
    "ase": ["Automated Software Engineering"],
    "issta": ["Software Testing Analysis"],
    "pldi": ["Programming Language Design Implementation"],
    "popl": ["Principles Programming Languages"],
    "ecoop": ["European Conference Object-Oriented Programming"],
    # CS – Theory
    "stoc": ["Symposium Theory Computing"],
    "focs": ["Foundations Computer Science"],
    "soda": ["Symposium Discrete Algorithms"],
    "lics": ["Logic Computer Science"],
    "icalp": ["Colloquium Automata Languages Programming"],
    # Multidisciplinary / top journals
    "nature": ["Nature journal", "Nature (journal)"],
    "science": ["Science journal", "Science (AAAS)"],
    "pnas": ["Proceedings National Academy Sciences"],
    "plos-one": ["PLOS ONE", "PLoS ONE", "Public Library Science ONE"],
    # Medicine
    "nejm": ["New England Journal of Medicine", "NEJM", "N Engl J Med"],
    "lancet": ["The Lancet"],
    "jama": ["Journal American Medical Association"],
    "bmj": ["British Medical Journal"],
    "nature-medicine": ["Nature Medicine", "Nat Med"],
    "miccai": ["Medical Image Computing Computer Assisted Intervention"],
    "amia": ["American Medical Informatics Association"],
    "isbi": ["IEEE Biomedical Imaging"],
    # Life sciences
    "cell": ["Cell (journal)"],
    "recomb": ["Research Computational Molecular Biology"],
    "ismb": ["Intelligent Systems Molecular Biology"],
    # Physical sciences
    "physical-review-letters": ["Phys Rev Lett", "PRL"],
    "jacs": ["Journal American Chemical Society", "J Am Chem Soc"],
    "aps-march-meeting": ["APS March Meeting", "American Physical Society March"],
    # Business/Econ
    "aer": ["American Economic Review"],
    "qje": ["Quarterly Journal Economics"],
    "management-science": ["Management Science (journal)"],
    "amj": ["Academy Management Journal"],
    "assa": ["Allied Social Science Associations"],
    # Law
    "harvard-law-review": ["Harvard Law Review"],
    "yale-law-journal": ["Yale Law Journal"],
    "aals": ["Association American Law Schools"],
    # Environmental
    "agu-fall-meeting": ["AGU Fall Meeting", "American Geophysical Union"],
    "egu": ["European Geosciences Union"],
    # Agriculture
    "asa-cssa-sssa": ["ASA CSSA SSSA", "Tri-Society Meeting", "Agronomy Crop Soil"],
    # Education
    "aera": ["American Educational Research Association"],
    # Social Sciences
    "asa": ["American Sociological Association"],
    "apa": ["American Psychological Association"],
}


def normalize_alias(alias: str) -> str:
    """Uppercase, strip punctuation and spaces for search index."""
    s = re.sub(r"[^A-Za-z0-9]", "", alias).upper()
    return s


def auto_variants(venue_key: str, acronym: str, full_name: str) -> list[str]:
    """Generate automatic alias variants from acronym."""
    variants: list[str] = []
    # Strip punctuation from acronym: "IEEE S&P" → "IEEESP"
    stripped = re.sub(r"[^A-Za-z0-9]", "", acronym)
    if stripped and stripped.upper() != acronym.upper().replace(" ", ""):
        variants.append(stripped.upper())
    # Lowercase variant
    if acronym and acronym != acronym.lower():
        variants.append(acronym.lower())
    return variants


def load_catalog() -> list[dict]:
    with CATALOG_PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build_key_map(rows: list[dict]) -> dict[str, dict]:
    """venue_key → row"""
    return {r["venue_key"]: r for r in rows}


def find_key_by_acronym(rows: list[dict], acr: str) -> str | None:
    na = re.sub(r"[^A-Za-z0-9]", "", acr).upper()
    for r in rows:
        if re.sub(r"[^A-Za-z0-9]", "", r["acronym"]).upper() == na:
            return r["venue_key"]
    return None


def main() -> None:
    rows = load_catalog()
    key_map = build_key_map(rows)
    print(f"Loaded {len(rows)} catalog rows")

    alias_rows: list[dict] = []
    seen: set[tuple[str, str]] = set()  # (venue_key, normalized_alias)

    def add_alias(vk: str, alias: str) -> None:
        na = normalize_alias(alias)
        if not na:
            return
        k = (vk, na)
        if k in seen:
            return
        seen.add(k)
        alias_rows.append({"venue_key": vk, "alias": alias, "normalized_alias": na})

    # 1. Seed aliases
    seeded = 0
    not_found = []
    for seed_key, aliases in ALIAS_SEEDS.items():
        # Resolve venue_key: exact match first, then acronym search
        vk = seed_key if seed_key in key_map else None
        if vk is None:
            vk = find_key_by_acronym(rows, seed_key.replace("-", " "))
        if vk is None:
            not_found.append(seed_key)
            # Still add as orphan-safe entry (validate script will warn)
            vk = seed_key
        for alias in aliases:
            add_alias(vk, alias)
        seeded += 1

    print(f"  Seeded aliases for {seeded} venues ({len(not_found)} unresolved keys)")
    if not_found:
        print(f"  Unresolved seed keys: {', '.join(not_found[:10])}")

    # 2. Auto-generate variants for every catalog row
    auto_count = 0
    for row in rows:
        vk = row["venue_key"]
        acr = row["acronym"]
        full = row["full_name"]
        # Always add acronym itself
        add_alias(vk, acr)
        # Auto variants
        for v in auto_variants(vk, acr, full):
            add_alias(vk, v)
            auto_count += 1

    print(f"  Auto-generated {auto_count} variants")
    print(f"  Total aliases: {len(alias_rows)}")

    with ALIASES_PATH.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ALIASES_FIELDS)
        w.writeheader()
        w.writerows(sorted(alias_rows, key=lambda r: r["venue_key"]))
    print(f"Wrote {ALIASES_PATH}")


if __name__ == "__main__":
    main()
