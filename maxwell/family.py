"""Read-only family integration for saved engineering studies."""
from ipaddress import ip_address
from urllib.parse import urlsplit

from fastapi import APIRouter
from fastapi.responses import JSONResponse, Response

from . import service
from .hoard_link import fam_open, fam_related
from .hoard_link.related_element import RELATED_JS

router = APIRouter()
RELATED_TIMEOUT_S = 4.0


def related_title(record: dict) -> str | None:
    title = record.get("name")
    if record.get("private") or not isinstance(title, str):
        return None
    return title if len(fam_related.distinctive_terms(title)) >= 2 else None


def _local_http(url: str | None) -> bool:
    try:
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or parts.username or parts.password:
            return False
        return parts.hostname == "localhost" or ip_address(parts.hostname).is_loopback
    except (TypeError, ValueError):
        return False


@router.get(fam_related.SCRIPT_PATH, include_in_schema=False)
def related_script():
    return Response(RELATED_JS, media_type="application/javascript", headers={"Cache-Control": "no-cache"})


@router.get(fam_related.RELATED_PATH, include_in_schema=False)
def related_record(uri: str = ""):
    parsed = fam_open.parse(uri)
    answer = fam_related.declined()
    if parsed and parsed["app"] == "maxwell" and parsed["kind"] == "record":
        try:
            record = service.record(parsed["id"])
        except KeyError:
            pass
        except (OSError, ValueError):
            answer = {"ok": False, "reason": "record_error", "items": []}
        else:
            if title := related_title(record):
                answer = fam_related.related(
                    uri=record["uri"], title=title, scope=fam_related.DEFAULT_SCOPE,
                    exclude_app="maxwell", timeout_s=RELATED_TIMEOUT_S,
                )
                answer["apps"] = [
                    {**app, "url": app.get("url") if _local_http(app.get("url")) else None}
                    for app in answer.get("apps", [])
                ]
                answer.pop("error", None)
    return JSONResponse(answer, headers={"Cache-Control": "no-store"})
