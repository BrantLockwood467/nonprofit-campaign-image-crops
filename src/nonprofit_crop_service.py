"""Crop nonprofit media into the variants used by a small web app."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = json.dumps(body).encode() if body is not None else None
        for attempt in range(4):
            request = Request(
                self.base_url + path,
                data=payload,
                method=method,
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as error:
                status = error.code
                raw = error.read()
                if status >= 500:
                    raise
                if status == 429 and attempt < 3:
                    delay = error.headers.get("Retry-After")
                    time.sleep(float(delay) if delay else 2**attempt)
                    continue
            except URLError:
                raise
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "request_rejected"), error, status)
            return envelope
        raise RuntimeError("request retry limit reached")

    def image_smart_crop(self, image: str, aspect: str) -> dict[str, Any]:
        capability = "image.smart_crop"
        return self.request("POST", "/v1/image/smart_crop", {"image": image, "aspect": aspect})

    def storage_bucket_create(self, name: str) -> dict[str, Any]:
        return self.request("POST", "/v1/storage/bucket/create", {"name": name})

    def storage_object_presign(self, bucket: str, key: str) -> dict[str, Any]:
        path = f"/v1/storage/object/presign/{quote(bucket, safe='')}/{quote(key, safe='')}"
        return self.request("POST", path, {"op": "put", "expires_seconds": 900, "content_type": "application/json"})


@dataclass(frozen=True)
class CampaignImage:
    image: Any
    campaign_slug: str
    donor_receipt: bool = False
    volunteer_reminder: bool = False
    campaign_report: bool = False


VARIANTS = {"donor_receipt": "4:3", "volunteer_reminder": "1:1", "campaign_report": "16:9"}


def requested_variants(item: CampaignImage) -> dict[str, str]:
    selected = {
        name: aspect
        for name, aspect in VARIANTS.items()
        if getattr(item, name)
    }
    return selected or {"campaign_report": VARIANTS["campaign_report"]}


def crop_campaign_image(client: InfraiClient, item: CampaignImage, bucket: str) -> dict[str, Any]:
    client.storage_bucket_create(bucket)
    results: dict[str, Any] = {}
    for name, aspect in requested_variants(item).items():
        crop = client.image_smart_crop(item.image, aspect)
        object_key = f"campaigns/{item.campaign_slug}/{name}.json"
        signed = client.storage_object_presign(bucket, object_key)
        results[name] = {"aspect": aspect, "crop": crop["data"], "upload": signed["data"]}
    return results


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    item = CampaignImage({"base64": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="}, "spring-meals", donor_receipt=True, volunteer_reminder=True, campaign_report=True)
    result = crop_campaign_image(InfraiClient(key), item, "nonprofit-media")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
