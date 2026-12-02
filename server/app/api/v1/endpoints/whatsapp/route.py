"""/api/v1/whatsapp/webhook: pesan masuk dari kanal tidak resmi dan resmi."""

import hmac
import json

from fastapi import APIRouter, HTTPException, Query, Request, Response, status

from app.core.config import settings
from app.db.session import session_factory
from app.services.wa import masuk
from app.services.wa.channel import CHANNELS, get_channel

router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


@router.get("/webhook/official")
async def verify_cloud_webhook(
    mode: str = Query("", alias="hub.mode"),
    token: str = Query("", alias="hub.verify_token"),
    challenge: str = Query("", alias="hub.challenge"),
) -> Response:
    """Langkah verifikasi Meta saat webhook didaftarkan."""
    expected = settings.WA_CLOUD_VERIFY_TOKEN.get_secret_value()
    if (
        settings.WA_CHANNEL != "official"
        or mode != "subscribe"
        or not expected
        or not hmac.compare_digest(token.encode(), expected.encode())
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ditolak.")
    return Response(challenge, media_type="text/plain")


@router.post("/webhook/{channel}")
async def receive(channel: str, request: Request) -> dict:
    # Hanya kanal yang sedang dipakai yang diterima; yang lain 404 agar tidak bisa dicoba-coba
    if channel not in CHANNELS or channel != settings.WA_CHANNEL:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tidak ditemukan.")
    body = await request.body()
    adapter = get_channel()
    if not adapter.authentic(body, request.headers):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ditolak.")
    try:
        payload = json.loads(body or b"{}")
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Isi tidak terbaca.") from None
    handled = 0
    for inbound in adapter.parse(payload if isinstance(payload, dict) else {}):
        await masuk.handle(session_factory, inbound, adapter.name)
        handled += 1
    return {"received": handled}
