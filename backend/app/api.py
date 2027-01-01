from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Request, Response, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from . import guard
from .credits import ActiveQuota, COST, CreditConflict, create_pending
from .events import event
from .auth import current_user
from .db import transaction
from .models import Account, Entry, Job
from .schemas import Balance, Generate, HistoryItem, JobView, Page, Submission

router = APIRouter(prefix="/api")


@router.get("/credits/balance", response_model=Balance)
def balance(user=Depends(current_user)):
    with transaction(user.id) as session:
        return session.get(Account, user.id)


def history(model, owner, page):
    query = (select(model).where(model.user_id == owner)
             .order_by(model.created_at.desc(), model.id.desc())
             .offset(page.offset).limit(page.limit))
    with transaction(owner) as session:
        return session.scalars(query).all()


@router.get("/credits/history", response_model=list[HistoryItem])
def credit_history(page: Annotated[Page, Query()], user=Depends(current_user)):
    return history(Entry, user.id, page)


@router.get("/jobs", response_model=list[JobView])
def jobs(page: Annotated[Page, Query()], user=Depends(current_user)):
    return history(Job, user.id, page)


@router.get("/jobs/{job_id}", response_model=JobView)
def job_detail(job_id: UUID, user=Depends(current_user)):
    with transaction(user.id) as session:
        job = session.scalar(select(Job).filter_by(user_id=user.id, id=job_id))
        if job is None:
            raise HTTPException(404)
        return job


@router.get("/generation-cost")
def generation_cost(user=Depends(current_user)):
    return {"credits": COST}


@router.post("/generate", status_code=202)
def generate(
    data: Generate,
    request: Request,
    response: Response,
    idempotency_key: Annotated[str, Header(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.-]+$")],
    user=Depends(current_user),
):
    guard.admit(request, user.id)
    correlation = request.state.request_id
    try:
        job = create_pending(user.id, Submission(request_key=idempotency_key, prompt=data.prompt),
                             correlation, active_limit=guard.ACTIVE_LIMIT)
    except ActiveQuota:
        request.state.security = "quota"
        raise HTTPException(429, headers={"Retry-After": "5"}) from None
    except CreditConflict as exc:
        return JSONResponse({"error": {"status": 409, "message": str(exc)}}, status_code=409)
    except SQLAlchemyError:
        event("api", "submission_unconfirmed", correlation=correlation, level="ERROR")
        raise HTTPException(503) from None
    location = f"/api/jobs/{job.id}"
    response.headers["Location"] = location
    response.headers["X-Request-ID"] = str(job.request_id)
    if job.request_id == correlation:
        event("api", "job_submitted", job.id, correlation)
        event("api", "credits_reserved", job.id, correlation, credits=job.cost)
    else:
        event("api", "submission_replayed", job.id, job.request_id)
    return {"job_id": job.id, "status": job.status, "status_url": location}
