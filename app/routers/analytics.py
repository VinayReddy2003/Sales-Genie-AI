from fastapi import Query
from app.models.lead_score import LeadScore
from app.models.outreach_campaign import OutreachCampaign
from app.models.sales_interaction import SalesInteraction, CRMActivity
from fastapi import Request

from fastapi import APIRouter, Depends
from sqlalchemy import select, func, case
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.lead import Lead

router = APIRouter(
    prefix="/api/analytics",
    tags=["Module 6 - Sales Analytics"]
)

@router.get("/summary")
def analytics_summary(
    active_only: bool = False,
    db: Session = Depends(get_db)
):
    is_open = Lead.is_active.is_(True) & (Lead.lead_status != "Converted")
    query = select(
        Lead.lead_status,
        Lead.industry,
        func.count(Lead.lead_id),
        func.sum(case((Lead.is_active.is_(True), 1), else_=0)),
        func.sum(Lead.engagement_score),
        func.sum(case((is_open, 1), else_=0)),
        func.count(case((is_open, Lead.estimated_deal_value_inr))),
        func.sum(case((is_open, Lead.estimated_deal_value_inr)))
    ).group_by(Lead.lead_status, Lead.industry)

    if active_only:
        query = query.where(Lead.is_active.is_(True))

    stages = {
        "New": 0,
        "Contacted": 0,
        "Qualified": 0,
        "Converted": 0
    }
    industries = {}
    total = active = 0
    engagement = 0.0

    open_count = known_count = known_value = 0
    for stage, industry, count, active_count, score, opened, known, amount in db.execute(query):
        open_count += opened or 0
        known_count += known or 0
        known_value += amount or 0
        stages[stage] = stages.get(stage, 0) + count
        name = industry or "Unspecified"
        industries[name] = industries.get(name, 0) + count
        total += count
        active += active_count or 0
        engagement += score or 0

    return {
        "total_leads": total,
        "active_leads": active,
        "qualified_leads": stages["Qualified"],
        "converted_leads": stages["Converted"],
        "conversion_rate": round(100 * stages["Converted"] / total, 2) if total else None,
        "average_engagement": round(engagement / total, 2) if total else None,
        "open_pipeline_value_inr": known_value if known_count else None,
        "open_pipeline_leads": open_count,
        "open_pipeline_known_values": known_count,
        "open_pipeline_missing_values": open_count - known_count,
        "pipeline_distribution": stages,
        "industry_distribution": industries
    }


@router.get('/response-time')
def response_time(request: Request):
    return request.app.state.response_metrics.summary()


@router.get('/lead-details')
def lead_details(
    lead_ids: list[int] = Query(..., min_length=1, max_length=100),
    db: Session = Depends(get_db)
):
    """Fetch latest score and activity counts with one indexed SQL statement."""
    ids = sorted(set(lead_ids))
    latest_id = (select(LeadScore.score_id)
        .where(LeadScore.lead_id == Lead.lead_id)
        .order_by(LeadScore.created_at.desc(), LeadScore.score_id.desc())
        .limit(1).correlate(Lead).scalar_subquery())
    def count_for(model):
        return (select(func.count()).select_from(model)
            .where(model.lead_id == Lead.lead_id).correlate(Lead).scalar_subquery())
    query = (select(Lead.lead_id, LeadScore.score_id, LeadScore.score,
        LeadScore.priority_band, LeadScore.conversion_probability,
        LeadScore.prediction_mode, LeadScore.recommended_action,
        count_for(OutreachCampaign).label('drafts'),
        count_for(SalesInteraction).label('conversations'),
        count_for(CRMActivity).label('activities'))
        .select_from(Lead).outerjoin(LeadScore, LeadScore.score_id == latest_id)
        .where(Lead.lead_id.in_(ids)))
    details = {}
    for row in db.execute(query).mappings():
        details[str(row['lead_id'])] = {
            'score': None if row['score_id'] is None else {
                key: row[key] for key in ('score', 'priority_band',
                    'conversion_probability', 'prediction_mode', 'recommended_action')},
            'drafts': row['drafts'], 'conversations': row['conversations'],
            'activities': row['activities']}
    return {'items': details, 'missing_lead_ids': sorted(set(ids) - {int(k) for k in details})}
