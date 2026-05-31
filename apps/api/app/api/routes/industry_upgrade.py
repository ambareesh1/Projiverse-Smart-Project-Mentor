"""Industry upgrade advisor endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.deps import IndustryUpgradeServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.industry_upgrade import IndustryUpgradeRead

router = APIRouter(
    prefix="/projects",
    tags=["industry"],
    responses={404: {"description": "Project not found"}},
)


@router.get(
    "/{project_id}/industry-upgrade",
    response_model=ApiResponse[IndustryUpgradeRead],
    summary="Get industry upgrade recommendations",
    description=(
        "Returns maturity assessment and prioritized improvements to reach industry quality. "
        "Stored as an industry explanation section; auto-generated if missing."
    ),
)
def get_industry_upgrade(
    project_id: uuid.UUID,
    service: IndustryUpgradeServiceDep,
) -> ApiResponse[IndustryUpgradeRead]:
    upgrade = service.get_upgrade(project_id)
    return success_response(upgrade, message="Industry upgrade advisor retrieved successfully")


@router.post(
    "/{project_id}/industry-upgrade/generate",
    response_model=ApiResponse[IndustryUpgradeRead],
    summary="Regenerate industry upgrade advisor",
    description="Rebuild recommendations from the latest project analysis.",
)
def generate_industry_upgrade(
    project_id: uuid.UUID,
    service: IndustryUpgradeServiceDep,
) -> ApiResponse[IndustryUpgradeRead]:
    upgrade = service.generate_and_persist(project_id)
    return success_response(upgrade, message="Industry upgrade advisor generated successfully")
