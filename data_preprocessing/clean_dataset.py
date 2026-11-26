#!/usr/bin/env python3
"""
Clean and Standardize Village Amenities Dataset for Nagpur District.

Source: datasets/raw/DH_2011_DCHB_Village_Release_2700.xlsx
Output: datasets/processed/nagpur_amenities_clean.csv

Filters strictly to District 505 (Nagpur), standardizes Census binary codes
(1=Available/A, 2=Not Available/NA), extracts institutional counts, and builds
standard amenity composite indicators.
"""

import os
import re
import csv
import sys
import openpyxl

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_EXCEL = os.path.join(BASE_DIR, "datasets", "raw", "DH_2011_DCHB_Village_Release_2700.xlsx")
OUTPUT_CSV = os.path.join(BASE_DIR, "datasets", "processed", "nagpur_amenities_clean.csv")

TARGET_DISTRICT_CODE = 505
TARGET_DISTRICT_NAME = "Nagpur"


def clean_amenities_dataset(raw_excel: str = RAW_EXCEL, output_csv: str = OUTPUT_CSV):
    print("=" * 70)
    print("CLEANING & STANDARDIZING NAGPUR CENSUS AMENITIES")
    print(f"Source: {raw_excel}")
    print("=" * 70)

    if not os.path.exists(raw_excel):
        raise FileNotFoundError(f"Raw Census Excel not found: {raw_excel}")

    wb = openpyxl.load_workbook(raw_excel, read_only=True)
    sheet_name = "Village_Data_2700" if "Village_Data_2700" in wb.sheetnames else wb.sheetnames[0]
    ws = wb[sheet_name]
    rows = ws.iter_rows(values_only=True)
    header = next(rows)

    clean_records = []
    taluka_counts = {}

    def val_to_int(val, default=0):
        if val is None or val == "" or str(val).strip() == "-":
            return default
        clean = str(val).replace(",", "").strip()
        return int(clean) if clean.isdigit() else default

    def val_to_float(val, default=0.0):
        if val is None or val == "" or str(val).strip() == "-":
            return default
        clean = str(val).replace(",", "").strip()
        try:
            return float(clean)
        except ValueError:
            return default

    def status_to_binary(val):
        """Census standard: 1 = Available / Yes, 2 = Not Available / No."""
        return 1 if val == 1 else 0

    for r in rows:
        dist_code = r[2]
        dist_name = str(r[3]).strip() if r[3] is not None else ""

        # Strictly filter to Nagpur District (Code 505)
        if dist_code != TARGET_DISTRICT_CODE and dist_name.lower() != TARGET_DISTRICT_NAME.lower():
            continue

        v_code = val_to_int(r[6])
        v_name = re.sub(r"\s+", " ", str(r[7]).strip()) if r[7] is not None else ""
        raw_sub_dist = str(r[5]).strip() if r[5] is not None else ""
        # Standardize "Nagpur (Rural)" -> "Nagpur Rural"
        sub_dist_name = "Nagpur Rural" if "nagpur" in raw_sub_dist.lower() else raw_sub_dist
        sub_dist_code = str(r[4]).strip() if r[4] is not None else ""

        area_ha = val_to_float(r[23])
        area_sqkm = round(area_ha / 100.0, 4)
        hh = val_to_int(r[24])
        pop_total = val_to_int(r[25])
        pop_male = val_to_int(r[26])
        pop_female = val_to_int(r[27])
        sc_total = val_to_int(r[28])
        st_total = val_to_int(r[31])

        is_inhabited = 1 if pop_total > 0 else 0

        # --- Drinking Water Amenities ---
        tap_treated = status_to_binary(r[207])
        tap_untreated = status_to_binary(r[210])
        covered_well = status_to_binary(r[213])
        uncovered_well = status_to_binary(r[216])
        hand_pump = status_to_binary(r[219])
        tube_well = status_to_binary(r[222])
        has_drinking_water = 1 if (tap_treated or tap_untreated or covered_well or hand_pump or tube_well) else 0

        # --- Education Amenities ---
        pre_prim = 1 if (status_to_binary(r[34]) or val_to_int(r[35]) > 0) else 0
        prim_govt = status_to_binary(r[41])
        prim_count = val_to_int(r[42]) + val_to_int(r[44])
        has_primary = 1 if (prim_govt or prim_count > 0) else 0

        mid_govt = status_to_binary(r[48])
        mid_count = val_to_int(r[49]) + val_to_int(r[51])
        has_middle = 1 if (mid_govt or mid_count > 0) else 0

        sec_govt = status_to_binary(r[55])
        sec_count = val_to_int(r[56]) + val_to_int(r[58])
        has_sec = 1 if (sec_govt or sec_count > 0) else 0

        sr_sec_govt = status_to_binary(r[62])
        sr_sec_count = val_to_int(r[63]) + val_to_int(r[65])
        has_sr_sec = 1 if (sr_sec_govt or sr_sec_count > 0) else 0

        college_govt = status_to_binary(r[69])
        college_count = val_to_int(r[70]) + val_to_int(r[72])
        has_college = 1 if (college_govt or college_count > 0) else 0

        has_education = 1 if (has_primary or has_middle or has_sec or has_sr_sec or has_college) else 0

        # --- Medical Amenities ---
        chc = val_to_int(r[132])
        phc = val_to_int(r[138])
        phsc = val_to_int(r[144])
        maternity = val_to_int(r[150])
        dispensary = val_to_int(r[174])
        hospital = val_to_int(r[162])

        has_phc = 1 if phc > 0 else 0
        has_subcentre = 1 if phsc > 0 else 0
        has_hospital = 1 if (hospital > 0 or chc > 0) else 0
        has_dispensary = 1 if dispensary > 0 else 0
        has_medical = 1 if (has_phc or has_subcentre or has_hospital or has_dispensary or maternity > 0) else 0

        # --- Electricity Amenities ---
        elec_dom = status_to_binary(r[357])
        elec_dom_hours = val_to_int(r[358], default=(12 if elec_dom else 0))
        elec_agr = status_to_binary(r[360])
        elec_comm = status_to_binary(r[363])
        elec_all = status_to_binary(r[366])
        has_electricity = 1 if (elec_dom or elec_agr or elec_all) else 0

        # --- Sanitation Amenities ---
        drain_closed = status_to_binary(r[237])
        drain_open = status_to_binary(r[238])
        drain_none = status_to_binary(r[239])
        toilet_comm = status_to_binary(r[245])
        has_sanitation = 1 if (drain_closed or drain_open or toilet_comm) else 0

        # --- Road Connectivity Amenities ---
        bus_service = status_to_binary(r[271])
        major_road = status_to_binary(r[297])
        pucca_road = status_to_binary(r[301])
        kuchha_road = status_to_binary(r[303])
        all_weather_road = status_to_binary(r[307])
        has_road = 1 if (pucca_road or all_weather_road or bus_service or major_road) else 0

        # --- Financial & Communication ---
        post_office = status_to_binary(r[252])
        pin_code = str(r[260]).strip() if r[260] is not None else ""
        comm_bank = status_to_binary(r[315])
        coop_bank = status_to_binary(r[317])
        atm = status_to_binary(r[321])
        has_bank = 1 if (comm_bank or coop_bank or atm) else 0

        record = {
            "village_code": v_code,
            "village_name": v_name,
            "district": "Nagpur",
            "sub_district": sub_dist_name,
            "sub_district_code": sub_dist_code,
            "area_hectares": area_ha,
            "area_sq_km": area_sqkm,
            "households": hh,
            "population_total": pop_total,
            "male_population": pop_male,
            "female_population": pop_female,
            "sc_population": sc_total,
            "st_population": st_total,
            "is_inhabited": is_inhabited,
            # Composite amenities
            "drinking_water": has_drinking_water,
            "education_facilities": has_education,
            "medical_facilities": has_medical,
            "road_connectivity": has_road,
            "electricity": has_electricity,
            "sanitation": has_sanitation,
            "banking_facility": has_bank,
            # Granular details
            "tap_water_treated": tap_treated,
            "tap_water_untreated": tap_untreated,
            "covered_well": covered_well,
            "hand_pump": hand_pump,
            "tube_well": tube_well,
            "primary_schools_count": prim_count,
            "middle_schools_count": mid_count,
            "secondary_schools_count": sec_count,
            "primary_health_centres": phc,
            "primary_health_sub_centres": phsc,
            "community_health_centres": chc,
            "dispensaries": dispensary,
            "hospitals": hospital,
            "electricity_domestic_hours": elec_dom_hours,
            "electricity_agricultural": elec_agr,
            "drainage_closed": drain_closed,
            "drainage_open": drain_open,
            "pucca_road": pucca_road,
            "public_bus_service": bus_service,
            "post_office": post_office,
            "pin_code": pin_code,
            "census_year": 2011,
            "source": "Census of India 2011 DCHB Village Release 2700"
        }

        clean_records.append(record)
        taluka_counts[sub_dist_name] = taluka_counts.get(sub_dist_name, 0) + 1

    wb.close()

    total_records = len(clean_records)
    inhabited_count = sum(r["is_inhabited"] for r in clean_records)
    uninhabited_count = total_records - inhabited_count

    print(f"Total Nagpur Village Records Processed: {total_records}")
    print(f"  - Inhabited Villages: {inhabited_count}")
    print(f"  - Uninhabited / Bechirag: {uninhabited_count}")
    print("Taluka Distribution:")
    for t_name, c in sorted(taluka_counts.items(), key=lambda x: -x[1]):
        print(f"  - {t_name:20s}: {c:4d} villages")

    # Save to CSV
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    fieldnames = list(clean_records[0].keys()) if clean_records else []
    with open(output_csv, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in clean_records:
            writer.writerow(r)

    print(f"Cleaned amenities saved to: {output_csv}")
    return clean_records


if __name__ == "__main__":
    clean_amenities_dataset()
