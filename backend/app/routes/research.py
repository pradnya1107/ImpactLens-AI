from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.rbac.permissions import require_roles
from app.agents.workflow import run_research


router = APIRouter(
    prefix="/api/research",
    tags=["Research"]
)


class ResearchRequest(BaseModel):
    question: str = Field(
        min_length=5,
        max_length=1000
    )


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

        return {
            "message": "Research completed successfully",
            "requested_by": current_user["email"],
            "research": result,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Research workflow failed."
        )