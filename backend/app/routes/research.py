import logging

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.rbac.permissions import require_roles
from app.agents.workflow import run_research
from app.database.repository import (
    get_research_run_by_id,
    get_user_research,
    save_research_run,
    update_research_visibility,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/research",
    tags=["Research"]
)


class ResearchRequest(BaseModel):
    question: str = Field(
        min_length=5,
        max_length=1000
    )


class VisibilityUpdateRequest(BaseModel):
    visibility: Literal["private", "shared"]


@router.get("/")
def research_dashboard(
    current_user: dict = Depends(
        require_roles("admin", "analyst")
    )
):
    return {
        "message": "Research access granted",
        "user": current_user["email"],
        "role": current_user["role"]
    }


@router.post("/run")
def execute_research(
    request: ResearchRequest,
    current_user: dict = Depends(
        require_roles("admin", "analyst")
    )
):
    try:
        result = run_research(request.question)

        saved_record = save_research_run(
            research_result=result,
            user_email=current_user["email"],
            user_role=current_user["role"]
        )

        return {
            "message": "Research completed and saved successfully",
            "research_id": saved_record["research_id"],
            "requested_by": current_user["email"],
            "research": result,
            "saved": True
        }

    except ValueError as error:
        logger.warning("Invalid research request: %s", error)
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        logger.exception("Research service or database error")
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:
        logger.exception("Research workflow failed")
        raise HTTPException(
            status_code=500,
            detail="Research workflow failed."
        )


@router.get("/history")
def research_history(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(
        require_roles("admin", "analyst")
    )
):
    try:
        records = get_user_research(
            user_email=current_user["email"],
            limit=limit
        )

        return {
            "total": len(records),
            "research_history": records
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        logger.exception("Research history database error")
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:
        logger.exception("Failed to retrieve research history")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve research history."
        )


@router.get("/{research_id}")
def get_research_detail(
    research_id: str,
    current_user: dict = Depends(
        require_roles("admin", "analyst")
    )
):
    try:
        allow_all = current_user["role"].lower() == "admin"
        record = get_research_run_by_id(
            research_id=research_id,
            user_email=current_user["email"],
            allow_all=allow_all,
        )

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Research run not found."
            )

        return {"research": record}

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        logger.exception("Research retrieval database error")
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:
        logger.exception("Failed to retrieve research run")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve research run."
        )


@router.patch("/{research_id}/visibility")
def set_research_visibility(
    research_id: str,
    payload: VisibilityUpdateRequest,
    current_user: dict = Depends(
        require_roles("admin", "analyst")
    )
):
    try:
        allow_all = str(current_user["role"]).strip().lower() == "admin"
        updated = update_research_visibility(
            research_id=research_id,
            visibility=payload.visibility,
            user_email=current_user["email"],
            allow_all=allow_all,
        )

        if updated is None:
            raise HTTPException(
                status_code=404,
                detail="Research run not found."
            )

        return {
            "research_id": updated["research_id"],
            "visibility": updated["visibility"],
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        logger.exception("Research visibility update database error")
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )
