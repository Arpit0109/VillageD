import io
import csv
from fastapi import APIRouter, Depends, HTTPException, Response, Query, Path
from fastapi.responses import Response
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional

from backend.app.database import get_db
from backend.app.models.village import Village
from backend.app.models.complaint import CitizenComplaint
from backend.app.schemas.report import (
    ReportGenerateRequest,
    ReportListItem,
    ReportDetailResponse,
)
from backend.app.services.report_service import report_service

router = APIRouter(prefix="/reports", tags=["Government Decision-Support Reports & Analytics"])


@router.post("/generate", summary="Generate Comprehensive Development Planning Report")
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db)
):
    """
    Generates an official multi-section government development planning report
    combining Village Profile, Demographics, Amenities Audit, Complaint Summary,
    XGBoost Priority Predictions, SHAP Explanations, GIS Hotspots, OR-Tools Project Allocations,
    and Scenario Comparisons. Supports JSON, downloadable PDF, and multi-tab Excel.
    """
    try:
        gen_result = report_service.generate_and_save_report(db=db, req=payload)
        fmt = (payload.format or "json").lower()

        if fmt == "pdf":
            return Response(
                content=gen_result["pdf_bytes"],
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f'attachment; filename="{gen_result["pdf_filename"]}"'
                }
            )
        elif fmt in ["excel", "xlsx"]:
            return Response(
                content=gen_result["excel_bytes"],
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={
                    "Content-Disposition": f'attachment; filename="{gen_result["excel_filename"]}"'
                }
            )
        else:
            return gen_result["report_data"]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to generate report: {str(e)}")


@router.get("", response_model=List[ReportListItem], summary="List Generated Reports")
@router.get("/", include_in_schema=False)
def list_reports(
    limit: int = Query(50, ge=1, le=200, description="Max reports to return"),
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Returns list of previously generated decision-support reports with download links.
    """
    return report_service.get_all_reports(db=db, limit=limit)


@router.get("/district-overview", summary="District-Wide Executive Briefing")
def get_district_overview_report(db: Session = Depends(get_db)):
    """
    Produces executive briefing for Nagpur District Collector and Zilla Parishad CEO.
    """
    villages = db.query(Village).filter(Village.district == "Nagpur", Village.is_rural == True).all()
    complaints = db.query(CitizenComplaint).all()

    total_villages = len(villages)
    total_population = sum(v.total_population for v in villages)
    avg_priority = round(sum(v.predicted_priority_score for v in villages) / max(1, total_villages), 2)

    critical_villages = [v for v in villages if v.priority_category == "Critical"]
    high_villages = [v for v in villages if v.priority_category == "High"]

    water_deficit = sum(1 for v in villages if v.tap_water_coverage_pct < 50.0)
    road_deficit = sum(1 for v in villages if not v.pucca_road_access)
    sanitation_deficit = sum(1 for v in villages if v.latrine_coverage_pct < 60.0)
    health_deficit = sum(1 for v in villages if v.distance_to_phc_km > 10.0)

    return {
        "report_title": "Nagpur District Rural Infrastructure Assessment & Priority Report",
        "administrative_scope": {
            "state": "Maharashtra",
            "district": "Nagpur",
            "rural_talukas_count": 13,
            "total_rural_villages_evaluated": total_villages,
            "total_rural_population_covered": total_population
        },
        "executive_summary": {
            "average_district_priority_score": avg_priority,
            "critical_villages_count": len(critical_villages),
            "critical_villages_population": sum(v.total_population for v in critical_villages),
            "high_priority_villages_count": len(high_villages),
            "grievances_recorded_total": len(complaints),
            "urgent_grievances_open": sum(1 for c in complaints if c.urgency_level == "High" and c.status != "Resolved")
        },
        "systemic_infrastructure_deficits": {
            "villages_with_under_50pct_tap_water": {
                "count": water_deficit,
                "percentage": round(water_deficit / max(1, total_villages) * 100.0, 1)
            },
            "villages_lacking_pucca_road": {
                "count": road_deficit,
                "percentage": round(road_deficit / max(1, total_villages) * 100.0, 1)
            },
            "villages_with_low_sanitation_coverage": {
                "count": sanitation_deficit,
                "percentage": round(sanitation_deficit / max(1, total_villages) * 100.0, 1)
            },
            "villages_over_10km_from_phc": {
                "count": health_deficit,
                "percentage": round(health_deficit / max(1, total_villages) * 100.0, 1)
            }
        },
        "top_10_urgent_villages": [
            {
                "id": v.id,
                "village_code": v.village_code,
                "village_name": v.village_name,
                "taluka_name": v.taluka_name,
                "population": v.total_population,
                "priority_score": v.predicted_priority_score,
                "tap_water_pct": v.tap_water_coverage_pct,
                "pucca_road": v.pucca_road_access,
                "distance_to_phc_km": v.distance_to_phc_km
            }
            for v in sorted(villages, key=lambda x: x.predicted_priority_score, reverse=True)[:10]
        ]
    }


@router.get("/export/csv", summary="Export Villages CSV")
def export_villages_csv(db: Session = Depends(get_db)):
    """
    Exports full Nagpur rural village directory as a CSV download.
    """
    villages_raw = db.query(Village).filter(Village.district == "Nagpur", Village.is_rural == True).all()
    villages = sorted(villages_raw, key=lambda v: v.predicted_priority_score, reverse=True)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        "Village Code", "Village Name", "Taluka", "District", "State",
        "Total Population", "Households", "Literacy Rate (%)",
        "Tap Water Coverage (%)", "Domestic Power (Hrs/Day)",
        "Pucca Road Access", "Bus Service Available", "Latrine Coverage (%)",
        "Distance to PHC (km)", "Predicted Priority Score", "Priority Category"
    ])
    
    for v in villages:
        writer.writerow([
            v.village_code, v.village_name, v.taluka_name, v.district, v.state,
            v.total_population, v.households_count, v.literacy_rate,
            v.tap_water_coverage_pct, v.electricity_domestic_hrs,
            "Yes" if v.pucca_road_access else "No",
            "Yes" if v.bus_service_available else "No",
            v.latrine_coverage_pct, v.distance_to_phc_km,
            v.predicted_priority_score, v.priority_category
        ])
        
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=nagpur_rural_villages_official.csv"}
    )


@router.get("/{report_id}", response_model=ReportDetailResponse, summary="Get Full Report by ID")
def get_report_by_id(
    report_id: int = Path(..., description="Unique report ID"),
    db: Session = Depends(get_db)
):
    """
    Returns full structured report data for a previously generated report.
    """
    rep = report_service.get_report_by_id(db=db, report_id=report_id)
    if not rep:
        raise HTTPException(status_code=404, detail=f"Report #{report_id} not found.")
    return rep


@router.get("/{report_id}/pdf", summary="Download Report as PDF")
def download_report_pdf(
    report_id: int = Path(..., description="Unique report ID"),
    db: Session = Depends(get_db)
):
    """
    Streams the downloadable ReportLab PDF file for this report.
    """
    result = report_service.get_report_file(db=db, report_id=report_id, file_type="pdf")
    if not result:
        raise HTTPException(status_code=404, detail=f"PDF for Report #{report_id} not found.")
    raw_bytes, filename, media_type = result
    return Response(
        content=raw_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/{report_id}/excel", summary="Download Report as Excel")
def download_report_excel(
    report_id: int = Path(..., description="Unique report ID"),
    db: Session = Depends(get_db)
):
    """
    Streams the downloadable multi-tab OpenPyXL Excel workbook for this report.
    """
    result = report_service.get_report_file(db=db, report_id=report_id, file_type="excel")
    if not result:
        raise HTTPException(status_code=404, detail=f"Excel workbook for Report #{report_id} not found.")
    raw_bytes, filename, media_type = result
    return Response(
        content=raw_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
