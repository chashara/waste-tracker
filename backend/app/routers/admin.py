from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.delete("/waste")
def delete_all_waste(confirm: str = "", db: Session = Depends(get_db)):
    """Deletes every waste entry. Restaurants and ingredients stay. Needs ?confirm=DELETE as a safety catch."""
    if confirm != "DELETE":
        raise HTTPException(status_code=400, detail="Type DELETE to confirm deleting all waste entries.")
    result = db.execute(delete(models.WasteEntry))
    db.commit()
    return {"deleted": result.rowcount}