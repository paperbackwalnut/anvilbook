"""Strict client for TradeSkillMaster's public WoW Forever CSV snapshots.

The endpoint layout and columns are intentionally explicit.  A changed or missing
field is an error rather than an invitation to guess what TSM meant.
"""

import csv
import io
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime

from . import __version__

BASE_URL = "https://public-data.tradeskillmaster.com"
REALM_COLUMNS = ("itemid", "name", "marketvalue", "minbuyout", "recent", "historical", "updatedat")
REGION_COLUMNS = ("itemid", "name", "marketvalue", "historical", "avgsaleprice", "salerate",
                  "soldperday", "updatedat")


class TsmError(RuntimeError):
    pass


@dataclass(frozen=True)
class Download:
    status: int
    text: str | None
    etag: str | None


def urls(region: str, realm: str = "pvp-horde") -> dict[str, str]:
    region = region.strip().lower()
    realm = realm.strip().lower()
    if region not in {"us", "eu", "tw", "kr"}:
        raise TsmError("TSM region must be one of: us, eu, tw, kr")
    if realm not in {"normal-alliance", "normal-horde", "pvp-alliance", "pvp-horde",
                     "roleplay-alliance", "roleplay-horde", "roleplay-pvp-alliance",
                     "roleplay-pvp-horde"}:
        raise TsmError(f"unsupported TSM Forever realm slug: {realm}")
    base = f"{BASE_URL}/forever/{region}"
    return {"region": f"{base}/region/items.csv", "realm": f"{base}/realm/{realm}/items.csv"}


def _timestamp(value: str) -> int:
    value = value.strip()
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    return int(datetime.fromisoformat(value).timestamp())


def _int(value: str) -> int | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def _float(value: str) -> float | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def parse(kind: str, text: str) -> tuple[list[tuple], int]:
    """Return validated rows and the newest source timestamp."""
    if kind not in {"realm", "region"}:
        raise TsmError(f"unknown TSM snapshot kind: {kind}")
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")))
    try:
        header = [h.strip().lower() for h in next(reader)]
    except StopIteration as e:
        raise TsmError("TSM file is empty") from e
    expected = REALM_COLUMNS if kind == "realm" else REGION_COLUMNS
    missing = [name for name in expected if name not in header]
    if missing:
        raise TsmError(f"unexpected TSM columns; missing {missing}; got {header}")
    col = {name: header.index(name) for name in expected}
    rows, stamps = [], []
    for record in reader:
        if not record or len(record) < len(header):
            continue
        item_id = _int(record[col["itemid"]])
        stamp_text = record[col["updatedat"]].strip()
        if item_id is None or not stamp_text:
            continue
        stamp = _timestamp(stamp_text)
        stamps.append(stamp)
        name = record[col["name"]].strip()
        if kind == "realm":
            rows.append((item_id, stamp, name, _int(record[col["marketvalue"]]),
                         _int(record[col["minbuyout"]]), _int(record[col["recent"]]),
                         _int(record[col["historical"]])))
        else:
            rows.append((item_id, stamp, name, _int(record[col["marketvalue"]]),
                         _int(record[col["historical"]]), _int(record[col["avgsaleprice"]]),
                         _float(record[col["salerate"]]), _float(record[col["soldperday"]])))
    if not rows:
        raise TsmError("TSM file has a header but no valid rows")
    return rows, max(stamps)


def download(url: str, timeout: float, etag: str | None = None) -> Download:
    headers = {"User-Agent": f"anvilbook/{__version__} (personal WoW Forever market dashboard)"}
    if etag:
        headers["If-None-Match"] = etag
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return Download(response.status, response.read().decode("utf-8-sig"),
                            response.headers.get("ETag"))
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return Download(304, None, etag)
        if e.code == 429:
            raise TsmError("TSM rate limited this computer (HTTP 429); the next scheduled update will retry") from e
        raise TsmError(f"TSM returned HTTP {e.code} for {url}") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise TsmError(f"TSM download failed for {url}: {e}") from e


def refresh(store, region: str, realm: str, timeout: float = 60) -> list[dict]:
    reports = []
    for kind, url in urls(region, realm).items():
        report = {"kind": kind, "url": url, "ok": False}
        try:
            cached = store.tsm_state(kind)
            response = download(url, timeout, cached.get("etag"))
            report["http"] = response.status
            if response.status == 304:
                report.update(ok=True, unchanged=True, updated_at=cached.get("updated_at"))
            else:
                rows, updated_at = parse(kind, response.text or "")
                inserted = store.add_tsm_snapshot(kind, rows, updated_at, response.etag, url)
                report.update(ok=True, rows=len(rows), new_rows=inserted, updated_at=updated_at,
                              unchanged=inserted == 0)
        except (TsmError, ValueError) as e:
            report["error"] = str(e)
        store.log_tsm_fetch(report)
        reports.append(report)
    return reports
