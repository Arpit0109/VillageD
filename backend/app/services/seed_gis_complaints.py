"""
Seed realistic geolocated citizen complaints across Nagpur rural villages.
Links complaints from datasets/processed/complaints_multilingual.csv to actual villages
in the target talukas, adding slight realistic geocoding offsets (100m - 300m) to represent
specific local points of failure (e.g. broken borewell, road pothole, damaged transformer).
"""

import os
import sys
import json
import random
import pandas as pd
from sqlalchemy.orm import Session
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from backend.app.database import SessionLocal
from backend.app.models.village import Village
from backend.app.models.complaint import CitizenComplaint

def seed_geolocated_complaints(db: Session, force: bool = False):
    existing_count = db.query(CitizenComplaint).count()
    if existing_count >= 100 and not force:
        print(f"[GIS Seeder] Already {existing_count} complaints present. Skipping.")
        return

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    csv_path = os.path.join(base_dir, "datasets", "processed", "complaints_multilingual.csv")
    if not os.path.exists(csv_path):
        print(f"[GIS Seeder] File not found: {csv_path}")
        return

    df = pd.read_csv(csv_path)
    # Filter out ambiguous edge cases
    if "is_edge_case" in df.columns:
        df = df[~df["is_edge_case"]].copy()

    # Preload villages by taluka
    villages = db.query(Village).filter(Village.district == "Nagpur", Village.is_rural == True).all()
    taluka_villages = {}
    for v in villages:
        t = v.sub_district or v.taluka_name or "Nagpur Rural"
        if t not in taluka_villages:
            taluka_villages[t] = []
        taluka_villages[t].append(v)

    random.seed(42)
    complaint_objs = []
    
    # Keep track of existing codes
    existing_codes = set([c.complaint_code for c in db.query(CitizenComplaint.complaint_code).all()])

    for idx, row in df.iterrows():
        t = str(row.get("taluka", "Nagpur Rural"))
        cat = str(row.get("category", "Water"))
        severity = str(row.get("severity", "Medium"))
        raw_text = str(row.get("text", ""))

        target_villages = taluka_villages.get(t, villages)
        if not target_villages:
            continue
            
        # Select village in that taluka
        v = target_villages[idx % len(target_villages)]

        code = f"CMP-NGP-{idx + 1:04d}"
        if code in existing_codes:
            continue

        # Add geocoded offset (approx 100m to 350m: 0.001 deg ~ 111m)
        lat_offset = random.uniform(-0.003, 0.003)
        lon_offset = random.uniform(-0.003, 0.003)

        c_lat = round(v.latitude + lat_offset, 5) if v.latitude else 21.1458
        c_lon = round(v.longitude + lon_offset, 5) if v.longitude else 79.0882

        dept_map = {
            "Water": "Rural Water Supply & MJP Division",
            "Roads": "Zilla Parishad Works Dept & PMGSY",
            "Healthcare": "District Health Office (DHO)",
            "Electricity": "MSEDCL Power Distribution",
            "Sanitation": "Swachh Bharat Grameen Cell",
            "Education": "Zilla Parishad Education Dept"
        }

        citizen_names = [
            "Ramesh Patil", "Sunita Deshmukh", "Anil Wanjari", "Pooja Thakre",
            "Vijay Raut", "Kavita Bhoyar", "Ganesh Madavi", "Rekha Kohale",
            "Sachin Gedam", "Shobha Uikey", "Pravin Meshram", "Meena Zade"
        ]

        c = CitizenComplaint(
            complaint_code=code,
            village_id=v.id,
            village_name=v.village_name,
            taluka_name=t,
            citizen_name=random.choice(citizen_names),
            phone_number=f"98{random.randint(10000000, 99999999)}",
            category=cat,
            raw_text=raw_text,
            priority=severity,
            status=random.choice(["Pending", "In_Progress", "Pending", "Pending"]),
            assigned_department=dept_map.get(cat, "District Grievance Cell"),
            confidence_score=round(random.uniform(0.85, 0.99), 3),
            sentiment="Negative" if severity in ["Critical", "High"] else "Neutral",
            latitude=c_lat,
            longitude=c_lon,
            created_at=datetime.utcnow()
        )
        complaint_objs.append(c)

    if complaint_objs:
        db.add_all(complaint_objs)
        db.commit()
        print(f"[GIS Seeder] Successfully seeded {len(complaint_objs)} geocoded complaints across Nagpur rural villages!")

if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_geolocated_complaints(db, force=True)
    finally:
        db.close()
