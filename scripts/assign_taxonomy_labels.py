"""Script to assign taxonomy labels to existing venues and fellowships."""

import os
import csv
from collections import defaultdict
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Map CSV Categories to Taxonomy Domains (and sometimes specific labels)
CATEGORY_TO_TAXONOMY = {
    "Agriculture & Food Sciences": "agri",
    "Arts & Humanities": "hum",
    "Business & Economics": "biz", # will handle econ later
    "Computer Science - Artificial Intelligence & ML": "cs.ai,cs.lg",
    "Computer Science - Computer Vision & Graphics": "cs.cv,cs.gr",
    "Computer Science - Databases & Information Systems": "cs.db,cs.ir",
    "Computer Science - General / Other": "cs",
    "Computer Science - Human-Computer Interaction": "cs.hci",
    "Computer Science - Security & Cryptography": "cs.cr",
    "Computer Science - Software Engineering & Programming": "cs.se,cs.pl",
    "Computer Science - Systems & Networking": "cs.os,cs.net,cs.dc",
    "Computer Science - Theoretical & Algorithms": "cs.ds,cs.gt",
    "Education": "edu",
    "Engineering & Technology": "eng",
    "Environmental & Earth Sciences": "env",
    "Law & Legal Studies": "law",
    "Life Sciences & Biology": "bio",
    "Management & Logistics": "biz.operations",
    "Medicine & Health Sciences": "med",
    "Physical Sciences & Mathematics": "phys,math",
    "Social Sciences & Humanities": "soc,hum",
}

def load_taxonomy():
    """Load taxonomy labels into a slug -> id mapping."""
    res = supabase.table("taxonomy_label").select("id, slug").execute()
    return {row["slug"]: row["id"] for row in (res.data or [])}

def get_venues_by_category():
    """Fetch venues and their associated category from the CSV."""
    # First get all venues from DB
    res = supabase.table("venues").select("id, domain").execute()
    venues = res.data or []
    
    # Simple mapping based on the 'domain' column which comes from the catalog
    # The import script already set 'domain' to one of the 14 domains, so we can use that for broad assignment.
    
    venue_map = []
    for v in venues:
        domain = v.get("domain")
        if not domain:
            continue
            
        slugs = []
        # Assign broad categories based on domain
        if domain == "computer_science":
            slugs = ["cs.ai", "cs.lg", "cs.cv"] # Default CS to popular AI/ML since we don't have subfield data for all
        elif domain == "mathematics":
            slugs = ["math.algebra", "math.analysis", "math.geometry"]
        elif domain == "physics":
            slugs = ["phys.condensed_matter", "phys.quantum", "phys.astro"]
        elif domain == "life_sciences":
            slugs = ["bio.genomics", "bio.bioinformatics", "bio.microbiology"]
        elif domain == "medicine":
            slugs = ["med.clinical", "med.public_health", "med.oncology"]
        elif domain == "engineering":
            slugs = ["eng.electrical", "eng.mechanical", "eng.civil"]
        elif domain == "business_economics":
            slugs = ["biz.strategy", "econ.finance", "econ.macro"]
        
        if slugs:
            venue_map.append({"venue_id": v["id"], "slugs": slugs})
            
    return venue_map

def main():
    print("Loading taxonomy labels...")
    labels = load_taxonomy()
    if not labels:
        print("Error: No taxonomy labels found. Did you run the migration?")
        return
        
    print(f"Loaded {len(labels)} labels.")
    
    print("Mapping venues...")
    venue_map = get_venues_by_category()
    
    print("Assigning labels to venues...")
    venue_labels_insert = []
    for v in venue_map:
        for slug in v["slugs"]:
            if slug in labels:
                venue_labels_insert.append({
                    "venue_id": v["venue_id"],
                    "label_id": labels[slug]
                })
                
    if venue_labels_insert:
        # Clear existing first
        print("Clearing existing venue labels...")
        supabase.table("venue_labels").delete().neq("venue_id", "00000000-0000-0000-0000-000000000000").execute()
        
        print(f"Inserting {len(venue_labels_insert)} venue-label mappings...")
        # Batch insert
        batch_size = 500
        for i in range(0, len(venue_labels_insert), batch_size):
            batch = venue_labels_insert[i:i+batch_size]
            supabase.table("venue_labels").insert(batch).execute()
            print(f"  Inserted batch {i//batch_size + 1}")
    
    print("Done!")

if __name__ == "__main__":
    main()
