"""Feature 033 — public inbound webhook endpoint.

The only unauthenticated-session write route in the system: authentication IS the HMAC
signature against the org's stored webhook secret (ADR-0014 §4). Responses are uniform —
401 for any signature problem, 202 for everything else — so nothing about linked resources
is enumerable from outside.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from agenith.identity.api.dependencies import get_db, get_settings_dep
from agenith.integrations.github.application.process_webhook import (
    InvalidWebhookSignature,
    process_webhook,
)

router = APIRouter()


@router.post("/webhooks/github/{organization_id}", status_code=status.HTTP_202_ACCEPTED)
async def github_webhook_route(
    organization_id: uuid.UUID,
    request: Request,
    x_github_event: str | None = Header(default=None),
    x_github_delivery: str | None = Header(default=None),
    x_hub_signature_256: str | None = Header(default=None),
    db=Depends(get_db),
    settings=Depends(get_settings_dep),
) -> dict:
    body = await request.body()
    if not x_github_event or not x_github_delivery:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": {"code": "unauthorized"}})
    try:
        result = process_webhook(
            db,
            settings.AI_CREDENTIAL_ENCRYPTION_KEY,
            organization_id,
            x_github_event,
            x_github_delivery,
            body,
            x_hub_signature_256,
        )
    except InvalidWebhookSignature:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": {"code": "unauthorized"}}
        ) from None
    return {"outcome": result.outcome}
