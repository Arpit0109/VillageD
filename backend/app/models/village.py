from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class Village(Base):
    __tablename__ = "villages"

    id = Column(Integer, primary_key=True, index=True)
    village_code = Column(String(20), unique=True, index=True, nullable=False)
    village_name = Column(String(100), index=True, nullable=False)
    district = Column(String(50), default="Nagpur", nullable=False)
    sub_district = Column(String(100), index=True, nullable=False)  # Taluka
    sub_district_code = Column(String(20), nullable=True)

    # Area & Geography
    area_hectares = Column(Float, default=0.0)
    area_sq_km = Column(Float, default=0.0)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Status flags
    is_inhabited = Column(Boolean, default=True, index=True)
    is_rural = Column(Boolean, default=True)
    census_year = Column(Integer, default=2011)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    demographics = relationship(
        "VillageDemographics",
        back_populates="village",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="joined"
    )
    amenities = relationship(
        "VillageAmenities",
        back_populates="village",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="joined"
    )
    sectors = relationship(
        "VillageSector",
        back_populates="village",
        cascade="all, delete-orphan"
    )
    complaints = relationship(
        "CitizenComplaint",
        back_populates="village",
        cascade="all, delete-orphan"
    )
    projects = relationship(
        "Project",
        back_populates="village",
        cascade="all, delete-orphan"
    )
    predictions = relationship(
        "PriorityPrediction",
        back_populates="village",
        cascade="all, delete-orphan"
    )

    # --- Seamless Compatibility Properties ---
    @property
    def taluka_name(self):
        return self.sub_district

    @taluka_name.setter
    def taluka_name(self, val):
        self.sub_district = val

    @property
    def state(self):
        return "Maharashtra"

    @state.setter
    def state(self, val):
        pass  # state is constant for Nagpur District

    @property
    def total_population(self):
        return self.demographics.population_total if self.demographics else 0

    @total_population.setter
    def total_population(self, val):
        from backend.app.models.village_demographics import VillageDemographics
        if self.demographics is None:
            self.demographics = VillageDemographics(village_id=self.id)
        val_int = int(val) if val is not None else 0
        self.demographics.population_total = val_int
        if not self.demographics.male_population:
            self.demographics.male_population = int(val_int * 0.51)
            self.demographics.female_population = int(val_int * 0.49)

    @property
    def male_population(self):
        return self.demographics.male_population if self.demographics else 0

    @male_population.setter
    def male_population(self, val):
        if self.demographics:
            self.demographics.male_population = int(val)

    @property
    def female_population(self):
        return self.demographics.female_population if self.demographics else 0

    @female_population.setter
    def female_population(self, val):
        if self.demographics:
            self.demographics.female_population = int(val)

    @property
    def total_households(self):
        return self.demographics.households if self.demographics else 0

    @total_households.setter
    def total_households(self, val):
        from backend.app.models.village_demographics import VillageDemographics
        if self.demographics is None:
            self.demographics = VillageDemographics(village_id=self.id)
        self.demographics.households = int(val) if val is not None else 0

    @property
    def households_count(self):
        return self.total_households

    @households_count.setter
    def households_count(self, val):
        self.total_households = val

    @property
    def literacy_rate(self):
        return self.demographics.literacy_rate if self.demographics else 0.0

    @literacy_rate.setter
    def literacy_rate(self, val):
        from backend.app.models.village_demographics import VillageDemographics
        if self.demographics is None:
            self.demographics = VillageDemographics(village_id=self.id)
        self.demographics.literacy_rate = float(val) if val is not None else 0.0

    @property
    def tap_water_coverage_pct(self):
        if not self.amenities:
            return 0.0
        return 100.0 if self.amenities.tap_water_treated else (50.0 if self.amenities.drinking_water else 0.0)

    @tap_water_coverage_pct.setter
    def tap_water_coverage_pct(self, val):
        from backend.app.models.village_amenities import VillageAmenities
        if self.amenities is None:
            self.amenities = VillageAmenities(village_id=self.id)
        cov = float(val) if val is not None else 0.0
        self.amenities.tap_water_treated = 1 if cov >= 50.0 else 0
        self.amenities.drinking_water = 1 if cov > 0 else 0

    @property
    def pucca_road_access(self):
        return bool(self.amenities and self.amenities.pucca_road)

    @pucca_road_access.setter
    def pucca_road_access(self, val):
        from backend.app.models.village_amenities import VillageAmenities
        if self.amenities is None:
            self.amenities = VillageAmenities(village_id=self.id)
        flag = 1 if val else 0
        self.amenities.pucca_road = flag
        self.amenities.road_connectivity = flag

    @property
    def bus_service_available(self):
        return bool(self.amenities and self.amenities.public_bus_service)

    @bus_service_available.setter
    def bus_service_available(self, val):
        from backend.app.models.village_amenities import VillageAmenities
        if self.amenities is None:
            self.amenities = VillageAmenities(village_id=self.id)
        self.amenities.public_bus_service = 1 if val else 0

    @property
    def latrine_coverage_pct(self):
        if not self.amenities:
            return 20.0
        return 80.0 if self.amenities.sanitation else 30.0

    @latrine_coverage_pct.setter
    def latrine_coverage_pct(self, val):
        from backend.app.models.village_amenities import VillageAmenities
        if self.amenities is None:
            self.amenities = VillageAmenities(village_id=self.id)
        self.amenities.sanitation = 1 if float(val or 0.0) >= 50.0 else 0

    @property
    def distance_to_phc_km(self):
        if not self.amenities:
            return 15.0
        return 0.0 if self.amenities.primary_health_centres > 0 else (4.0 if self.amenities.medical_facilities else 12.0)

    @distance_to_phc_km.setter
    def distance_to_phc_km(self, val):
        from backend.app.models.village_amenities import VillageAmenities
        if self.amenities is None:
            self.amenities = VillageAmenities(village_id=self.id)
        self.amenities.medical_facilities = 1 if float(val or 15.0) <= 5.0 else 0

    @property
    def sub_centre_available(self):
        return bool(self.amenities and self.amenities.primary_health_sub_centres > 0)

    @sub_centre_available.setter
    def sub_centre_available(self, val):
        from backend.app.models.village_amenities import VillageAmenities
        if self.amenities is None:
            self.amenities = VillageAmenities(village_id=self.id)
        self.amenities.primary_health_sub_centres = 1 if val else 0

    @property
    def drainage_type(self):
        if not self.amenities:
            return "None"
        if self.amenities.drainage_closed:
            return "Closed"
        elif self.amenities.drainage_open:
            return "Open"
        return "None"

    @property
    def middle_school_count(self):
        return self.amenities.middle_schools_count if self.amenities else 0

    @property
    def electricity_domestic_hrs(self):
        return float(self.amenities.electricity_domestic_hours if self.amenities else 12)

    @electricity_domestic_hrs.setter
    def electricity_domestic_hrs(self, val):
        from backend.app.models.village_amenities import VillageAmenities
        if self.amenities is None:
            self.amenities = VillageAmenities(village_id=self.id)
        self.amenities.electricity_domestic_hours = int(val or 12)

    @property
    def electricity_agri_hrs(self):
        return 8.0 if (self.amenities and self.amenities.electricity_agricultural) else 4.0

    @property
    def distance_to_subdistrict_hq_km(self):
        return 10.0

    @property
    def solid_waste_management(self):
        return bool(self.amenities and self.amenities.sanitation)

    @property
    def primary_school_count(self):
        return self.amenities.primary_schools_count if self.amenities else 0

    @property
    def predicted_priority_score(self):
        if hasattr(self, "_predicted_priority_score") and self._predicted_priority_score is not None:
            return self._predicted_priority_score
        if not self.is_inhabited:
            return 0.0
        score = 80.0
        if self.amenities:
            if self.amenities.drinking_water:
                score -= 15.0
            if self.amenities.education_facilities:
                score -= 15.0
            if self.amenities.medical_facilities:
                score -= 15.0
            if self.amenities.road_connectivity:
                score -= 10.0
            if self.amenities.electricity:
                score -= 10.0
        return round(max(5.0, min(95.0, score)), 2)

    @predicted_priority_score.setter
    def predicted_priority_score(self, val):
        self._predicted_priority_score = float(val) if val is not None else None

    @property
    def priority_category(self):
        if hasattr(self, "_priority_category") and self._priority_category is not None:
            return self._priority_category
        if not self.is_inhabited:
            return "Not Applicable"
        p = self.predicted_priority_score
        if p >= 70.0:
            return "Critical"
        elif p >= 50.0:
            return "High"
        elif p >= 30.0:
            return "Medium"
        return "Low"

    @priority_category.setter
    def priority_category(self, val):
        self._priority_category = str(val) if val is not None else None
