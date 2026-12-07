from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import MoneyIn, MoneyOut


class CentreCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Apollo Diagnostics - Indiranagar",
                "location": "100 Feet Road, Indiranagar, Bengaluru, Karnataka",
                "contact": "+91-80-25251122",
                "is_active": True,
            }
        }
    )

    name: str = Field(min_length=1, max_length=150, description="Centre display name.")
    location: str = Field(min_length=1, max_length=200, description="Street address / area / city.")
    contact: str | None = Field(default=None, max_length=100, description="Phone number or e-mail.")
    is_active: bool = Field(default=True, description="Inactive centres are hidden from listings.")


class CentreRead(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "Apollo Diagnostics - Indiranagar",
                "location": "100 Feet Road, Indiranagar, Bengaluru, Karnataka",
                "contact": "+91-80-25251122",
                "is_active": True,
                "created_at": "2026-12-07T09:30:00Z",
            }
        },
    )

    id: int
    name: str
    location: str
    contact: str | None
    is_active: bool
    created_at: datetime


class TestCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Lipid Profile Panel",
                "description": "Measures cholesterol and triglyceride levels to assess cardiovascular risk.",
                "category": "Biochemistry",
            }
        }
    )

    name: str = Field(min_length=1, max_length=150, description="Test name.")
    description: str | None = Field(default=None, description="What the test measures.")
    category: str | None = Field(default=None, max_length=100, description="Grouping, e.g. Hematology, Radiology.")


class TestRead(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 2,
                "name": "Lipid Profile Panel",
                "description": "Measures cholesterol and triglyceride levels to assess cardiovascular risk.",
                "category": "Biochemistry",
            }
        },
    )

    id: int
    name: str
    description: str | None
    category: str | None


class CentreTestCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"test_id": 2, "price": 750.0, "turnaround_hours": 24}}
    )

    test_id: int = Field(description="Id of an existing catalogue test.")
    price: MoneyIn = Field(description="Price in INR, up to 2 decimal places (must be > 0).")
    turnaround_hours: int = Field(default=24, gt=0, le=24 * 60, description="Hours until the report is ready.")


class CentreTestUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"price": 799.0, "turnaround_hours": 18}})

    price: MoneyIn | None = Field(default=None, description="New price. Existing bookings keep their locked price.")
    turnaround_hours: int | None = Field(default=None, gt=0, le=24 * 60)


class CentreTestRead(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "centre_id": 1,
                "test": {
                    "id": 2,
                    "name": "Lipid Profile Panel",
                    "description": "Measures cholesterol and triglyceride levels to assess cardiovascular risk.",
                    "category": "Biochemistry",
                },
                "price": 750.0,
                "turnaround_hours": 24,
            }
        },
    )

    centre_id: int
    test: TestRead
    price: MoneyOut = Field(description="Current price in INR.")
    turnaround_hours: int
