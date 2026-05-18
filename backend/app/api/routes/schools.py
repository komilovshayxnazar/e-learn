from uuid import UUID
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.school import School
from app.schemas.school import SchoolCreate, SchoolResponse
from app.core.security import get_current_user

router = APIRouter(prefix="/schools", tags=["Schools"])


@router.post("/", response_model=SchoolResponse, status_code=status.HTTP_201_CREATED)
async def create_school(
    data: SchoolCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new school (admin role required)."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only admins can create schools")

    school = School(name=data.name, region=data.region)
    db.add(school)
    await db.flush()
    await db.refresh(school)
    return school


@router.get("/{school_id}", response_model=SchoolResponse)
async def get_school(
    school_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get a school by ID."""
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(status_code=404, detail="School not found")
    return school


@router.get("/", response_model=List[SchoolResponse])
async def list_schools(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all schools."""
    result = await db.execute(select(School).order_by(School.name))
    schools = result.scalars().all()
    return schools