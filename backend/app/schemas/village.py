from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import datetime


class VillageDemographicsResponse(BaseModel):
    id: Optional[int] = None
    village_id: int
    households: int = 0
    population_total: int = 0
    male_population: int = 0
    female_population: int = 0
    child_population_0_6: int = 0
    sc_population: int = 0
    st_population: int = 0
    literates_total: int = 0
    literates_male: int = 0
    literates_female: int = 0
    literacy_rate: float = 0.0
    total_workers: int = 0
    agricultural_workers: int = 0

    model_config = ConfigDict(from_attributes=True)


class VillageAmenitiesResponse(BaseModel):
    id: Optional[int] = None
    village_id: int
    drinking_water: int = 0
    tap_water_treated: int = 0
    tap_water_untreated: int = 0
    covered_well: int = 0
    hand_pump: int = 0
    tube_well: int = 0

    education_facilities: int = 0
    primary_schools_count: int = 0
    middle_schools_count: int = 0
    secondary_schools_count: int = 0
    senior_secondary_schools_count: int = 0
    colleges_count: int = 0

    medical_facilities: int = 0
    primary_health_centres: int = 0
    primary_health_sub_centres: int = 0
    community_health_centres: int = 0
    dispensaries: int = 0
    hospitals: int = 0

    electricity: int = 0
    electricity_domestic_hours: int = 12
    electricity_agricultural: int = 0

    sanitation: int = 0
    drainage_closed: int = 0
    drainage_open: int = 0
    community_toilet: int = 0

    road_connectivity: int = 0
    pucca_road: int = 0
    public_bus_service: int = 0

    post_office: int = 0
    banking_facility: int = 0
    pin_code: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class VillageSectorResponse(BaseModel):
    id: int
    village_id: int
    sector_name: str
    score: float = 0.0
    deficit_level: str = "Medium"
    investment_needed: float = 0.0

    model_config = ConfigDict(from_attributes=True)


class VillageResponse(BaseModel):
    id: int
    village_code: str
    village_name: str
    district: str = "Nagpur"
    sub_district: str  # Taluka
    sub_district_code: Optional[str] = None
    area_hectares: float = 0.0
    area_sq_km: float = 0.0
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_inhabited: bool = True
    is_rural: bool = True
    census_year: int = 2011

    # Optional nested relational representations
    demographics: Optional[VillageDemographicsResponse] = None
    amenities: Optional[VillageAmenitiesResponse] = None

    # Computed / compatibility convenience fields
    taluka_name: Optional[str] = None
    total_population: Optional[int] = None
    literacy_rate: Optional[float] = None
    predicted_priority_score: Optional[float] = None
    priority_category: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class VillageListResponse(BaseModel):
    items: List[VillageResponse]
    total: int
    page: int
    limit: int
    total_pages: int

    model_config = ConfigDict(from_attributes=True)


class VillageSummary(BaseModel):
    total_villages: int
    inhabited_villages: int
    uninhabited_villages: int
    total_rural_population: int
    average_literacy_rate: float
    talukas_covered: int
    taluka_breakdown: List[dict]
    total_population: Optional[int] = None
    talukas_count: Optional[int] = None
    avg_priority_score: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)
