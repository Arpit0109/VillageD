from sqlalchemy import Column, Integer, String, Boolean, DateTime
from datetime import datetime
from backend.app.database import Base
from backend.app.core.security import verify_password, get_password_hash, normalize_role, ROLE_ADMIN, ROLE_OFFICER


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    role = Column(String(30), default=ROLE_OFFICER, index=True)  # Administrator, Officer
    department = Column(String(100), default="Rural Development & Panchayati Raj")
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def canonical_role(self) -> str:
        return normalize_role(self.role)

    @property
    def is_administrator(self) -> bool:
        return self.canonical_role == ROLE_ADMIN

    @property
    def is_officer(self) -> bool:
        return self.canonical_role == ROLE_OFFICER

    def verify_password(self, plain_password: str) -> bool:
        return verify_password(plain_password, self.hashed_password)

    def set_password(self, plain_password: str) -> None:
        self.hashed_password = get_password_hash(plain_password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.canonical_role,
            "department": self.department,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
            "updated_at": self.updated_at.isoformat() + "Z" if self.updated_at else None,
        }
