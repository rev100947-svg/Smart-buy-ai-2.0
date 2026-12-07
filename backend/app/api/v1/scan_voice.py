from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ai.vision_scan import VisionScanService
from app.ai.voice_router import VoiceCommandRouter
from app.core.config import get_settings
from app.core.database import get_db
from app.middleware.auth import get_current_user, get_optional_user, scan_rate_limiter
from app.models.models import ScanResult, ScanSession, UncataloguedProductRequest, User

router = APIRouter(tags=["Live Camera Scan & Voice Commands"])
scan_svc = VisionScanService()
voice_router = VoiceCommandRouter()
settings = get_settings()


class ScanIdentifyRequest(BaseModel):
    barcode: Optional[str] = Field(default=None, max_length=64)
    ocr_text: Optional[str] = Field(default=None, max_length=500)
    image_base64: Optional[str] = None
    filename_hint: Optional[str] = Field(default=None, max_length=200)
    save_scan_opt_in: bool = False


@router.post("/scan/identify")
def identify_scanned_object(
    payload: ScanIdentifyRequest,
    request: Request,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    scan_rate_limiter.check(f"scan:{client_ip}")
    if not (payload.barcode or payload.ocr_text or payload.image_base64 or payload.filename_hint):
        raise HTTPException(status_code=400, detail="Provide barcode, label text, or a captured image frame.")
    try:
        return scan_svc.identify(
            db=db,
            barcode=payload.barcode,
            ocr_text=payload.ocr_text,
            image_base64=payload.image_base64,
            filename_hint=payload.filename_hint,
            save_scan_opt_in=payload.save_scan_opt_in,
            user_id=user.id if user else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class ScanConfirmRequest(BaseModel):
    session_token: str
    product_id: int
    variant_id: Optional[int] = None


@router.post("/scan/confirm")
def confirm_scan_candidate(payload: ScanConfirmRequest, db: Session = Depends(get_db)):
    sess = db.query(ScanSession).filter(ScanSession.session_token == payload.session_token).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Scan session not found")
    results = db.query(ScanResult).filter(ScanResult.scan_session_id == sess.id).all()
    for r in results:
        r.confirmed_by_user = r.product_id == payload.product_id
    db.commit()
    return {"status": "confirmed", "product_id": payload.product_id, "variant_id": payload.variant_id}


class UncataloguedRequestCreate(BaseModel):
    detected_name: str = Field(..., min_length=2, max_length=255)
    barcode: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = Field(default=None, max_length=1000)


@router.post("/scan/submit-uncatalogued", status_code=201)
def submit_uncatalogued_product(
    payload: UncataloguedRequestCreate,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    req = UncataloguedProductRequest(
        user_id=user.id if user else None,
        detected_name=payload.detected_name.strip(),
        barcode=payload.barcode.strip() if payload.barcode else None,
        notes=payload.notes,
        status="pending",
    )
    db.add(req)
    db.commit()
    return {"id": req.id, "status": "queued_for_admin_review"}


@router.get("/scan/history")
def list_scan_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = (
        db.query(ScanSession)
        .filter(ScanSession.user_id == user.id, ScanSession.save_scan_opt_in == True)
        .order_by(ScanSession.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "history": [
            {
                "session_token": s.session_token,
                "input_mode": s.input_mode,
                "detected_barcode": s.detected_barcode,
                "ocr_text": s.ocr_text,
                "created_at": s.created_at.isoformat(),
            }
            for s in sessions
        ]
    }


@router.delete("/scan/history")
def delete_scan_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    deleted = db.query(ScanSession).filter(ScanSession.user_id == user.id).delete()
    db.commit()
    return {"status": "deleted", "count": deleted}


# --- 6.8 Voice Commands ---
class VoiceTranscribeRequest(BaseModel):
    text_fallback: Optional[str] = None
    language: str = "en"


@router.post("/voice/transcribe")
def backend_stt_transcribe(payload: VoiceTranscribeRequest):
    stt_configured = bool(settings.STT_API_KEY)
    return {
        "provider": "cloud_stt" if stt_configured else "browser_web_speech_api",
        "language": payload.language,
        "transcript": payload.text_fallback or "",
        "audio_stored": False,
        "note": (
            "STT provider key configured on server."
            if stt_configured
            else "Using client-side Web Speech API fallback; raw audio is never transmitted or stored by default."
        ),
    }


class VoiceSpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1500)
    language: str = "en"
    speed: float = Field(default=1.0, ge=0.6, le=2.0)


@router.post("/voice/speak")
def backend_tts_speak(payload: VoiceSpeakRequest):
    tts_configured = bool(settings.TTS_API_KEY)
    return {
        "provider": "cloud_tts" if tts_configured else "browser_speech_synthesis",
        "language": payload.language,
        "speed": payload.speed,
        "text": payload.text,
        "audio_url": None,
        "use_browser_tts": not tts_configured,
    }


class VoiceCommandRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=500)
    language: str = "en"
    current_product_id: Optional[int] = None
    save_transcript_opt_in: bool = False


@router.post("/voice/command")
def execute_voice_command(
    payload: VoiceCommandRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return voice_router.route(
        db=db,
        transcript=payload.transcript,
        language=payload.language,
        current_product_id=payload.current_product_id,
        save_transcript_opt_in=payload.save_transcript_opt_in,
        user_id=user.id if user else None,
    )
