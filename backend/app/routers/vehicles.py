
from fastapi import APIRouter, Depends, HTTPException
from database import get_db

router = APIRouter(
    prefix="/vehicles",
    tags=["Vehicles"]
)


@router.get("/")
def get_vehicles(db = Depends(get_db)):

    try:
        with db.cursor(dictionary=True) as cursor:

            cursor.execute("SELECT * FROM vehicles")

            vehicles = cursor.fetchall()

            return vehicles

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
