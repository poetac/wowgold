"""Blizzard web API client for World of Warcraft: Forever.

Facts this client relies on (verified by the community in Nov 2026, see docs/API_NOTES.md):
  * namespaces end in forever-{region}: dynamic-forever-us, static-forever-us, profile-forever-us
  * rulesets replace realms: GET /data/wow/ruleset/index
  * auction index needs a trailing slash: GET /data/wow/ruleset/{id}/auctions/
  * item auctions:  GET /data/wow/ruleset/{id}/auctions/{house}
  * commodities:    GET /data/wow/ruleset/{id}/auctions/{house}/commodities
  * snapshots refresh about hourly; we send If-Modified-Since to skip unchanged ones
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from typing import Any

import requests

log = logging.getLogger(__name__)

OAUTH_URL = "https://oauth.battle.net/token"


class ApiError(RuntimeError):
    pass


class BudgetExceeded(ApiError):
    """This run's time for Blizzard calls is used up: stop, keep what was fetched, the next run carries on (F12)."""


@dataclass
class ApiResponse:
    status: int
    data: Any
    last_modified: str | None
    url: str

    @property
    def not_modified(self) -> bool:
        return self.status == 304


class BlizzardClient:
    def __init__(
        self,
        client_id: str | None = None,
        client_secret: str | None = None,
        region: str = "us",
        locale: str = "en_US",
        dynamic_ns: str | None = None,
        static_ns: str | None = None,
        session: requests.Session | None = None,
        timeout: float | tuple[float, float] = (10.0, 45.0),
    ):
        self.client_id = client_id or os.environ.get("BLIZZARD_CLIENT_ID", "")
        self.client_secret = client_secret or os.environ.get("BLIZZARD_CLIENT_SECRET", "")
        self.region = region
        self.locale = locale
        self.dynamic_ns = dynamic_ns or f"dynamic-forever-{region}"
        self.static_ns = static_ns or f"static-forever-{region}"
        self.base = f"https://{region}.api.blizzard.com"
        self.http = session or requests.Session()
        self.http.headers.update({"Accept-Encoding": "gzip", "User-Agent": "wowgold/0.1 (+github.com/poetac/wowgold)"})
        self.timeout = timeout          # (connect, read) seconds: a slow API must not hang the run
        self._token: str | None = None
        self._token_expiry = 0.0
        self.deadline: float | None = None
        self.calls = 0

    def budget(self, seconds: float | None) -> None:
        """From now on, give up (BudgetExceeded) once `seconds` have passed; None lifts the limit."""
        self.deadline = None if seconds is None else time.monotonic() + float(seconds)

    def _check_budget(self) -> None:
        if self.deadline is not None and time.monotonic() > self.deadline:
            raise BudgetExceeded("time budget for Blizzard calls used up")

    # ------------------------------------------------------------------ auth
    @property
    def configured(self) -> bool:
        return bool(self.client_id and self.client_secret)

    def token(self) -> str:
        if self._token and time.time() < self._token_expiry - 60:
            return self._token
        if not self.configured:
            raise ApiError("BLIZZARD_CLIENT_ID / BLIZZARD_CLIENT_SECRET are not set")
        r = self.http.post(
            OAUTH_URL,
            data={"grant_type": "client_credentials"},
            auth=(self.client_id, self.client_secret),
            timeout=(10, 30),
        )
        if r.status_code != 200:
            raise ApiError(f"OAuth failed: HTTP {r.status_code}")
        # a 200 with an HTML page or a body without a token (an outage page, a proxy) is an API error like any other,
        # never a KeyError/ValueError that reads like a bug in our code
        try:
            body = r.json()
            token = str(body["access_token"])
            expires = float(body.get("expires_in") or 3600)
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ApiError("OAuth failed: no token in the answer") from None
        if not token:
            raise ApiError("OAuth failed: empty token")
        self._token = token
        self._token_expiry = time.time() + expires
        return self._token

    # --------------------------------------------------------------- request
    def get(
        self,
        path: str,
        namespace: str,
        params: dict | None = None,
        if_modified_since: str | None = None,
        retries: int = 4,
    ) -> ApiResponse:
        url = self.base + path
        q = {"namespace": namespace, "locale": self.locale}
        if params:
            q.update(params)
        last_exc: Exception | None = None
        for attempt in range(retries):
            self._check_budget()
            self.calls += 1
            headers = {"Authorization": f"Bearer {self.token()}"}
            if if_modified_since:
                headers["If-Modified-Since"] = if_modified_since
            try:
                r = self.http.get(url, params=q, headers=headers, timeout=self.timeout)
            except requests.RequestException as exc:  # network hiccup
                last_exc = ApiError(type(exc).__name__)
                time.sleep(min(8, 2 ** attempt))
                continue
            if r.status_code == 304:
                return ApiResponse(304, None, r.headers.get("Last-Modified") or if_modified_since, url)
            if r.status_code == 401:  # token expired early
                self._token = None
                last_exc = ApiError(f"HTTP 401 for {path}")
                continue
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(_retry_wait(r, attempt))
                last_exc = ApiError(f"HTTP {r.status_code} for {path}")
                continue
            if r.status_code == 404:
                return ApiResponse(404, None, None, url)
            if r.status_code != 200:
                raise ApiError(f"HTTP {r.status_code} for {path}")
            # A 200 whose body is not JSON (a cut-off transfer of the 20 MB auctions file, an HTML maintenance page)
            # is retried like a 5xx: before, the ValueError escaped and cost the house this run without a retry.
            try:
                data = r.json()
            except ValueError:
                time.sleep(min(8, 2 ** attempt))
                last_exc = ApiError(f"unreadable body for {path}")
                continue
            return ApiResponse(200, data, r.headers.get("Last-Modified"), url)
        raise ApiError(f"giving up on {path}: {last_exc}")

    # -------------------------------------------------------------- dynamic
    def ruleset_index(self) -> dict:
        return self.get("/data/wow/ruleset/index", self.dynamic_ns).data or {}

    def auction_index(self, ruleset_id: int) -> dict:
        # The trailing slash is required on Forever.
        return self.get(f"/data/wow/ruleset/{ruleset_id}/auctions/", self.dynamic_ns).data or {}

    # `retries` is the number of attempts (get's own default: 4). The Hardcore watch asks once: a house that is not
    # open yet may answer with an error, and retrying it would spend the run's time on nothing.
    def auctions(self, ruleset_id: int, house_id: int, if_modified_since: str | None = None,
                 retries: int = 4) -> ApiResponse:
        return self.get(f"/data/wow/ruleset/{ruleset_id}/auctions/{house_id}", self.dynamic_ns,
                        if_modified_since=if_modified_since, retries=retries)

    def commodities(self, ruleset_id: int, house_id: int, if_modified_since: str | None = None,
                    retries: int = 4) -> ApiResponse:
        return self.get(f"/data/wow/ruleset/{ruleset_id}/auctions/{house_id}/commodities", self.dynamic_ns,
                        if_modified_since=if_modified_since, retries=retries)

    # --------------------------------------------------------------- static
    def item(self, item_id: int) -> dict | None:
        r = self.get(f"/data/wow/item/{item_id}", self.static_ns)
        return r.data if r.status == 200 else None

    def item_search(self, name: str, page: int = 1) -> list[dict]:
        r = self.get(
            "/data/wow/search/item",
            self.static_ns,
            params={f"name.{self.locale}": name, "orderby": "id", "_page": page, "_pageSize": 100},
        )
        if r.status != 200 or not r.data:
            return []
        return r.data.get("results", [])

    def profession_index(self) -> dict:
        return self.get("/data/wow/profession/index", self.static_ns).data or {}

    def profession(self, profession_id: int) -> dict:
        return self.get(f"/data/wow/profession/{profession_id}", self.static_ns).data or {}

    def skill_tier(self, profession_id: int, tier_id: int) -> dict:
        return self.get(f"/data/wow/profession/{profession_id}/skill-tier/{tier_id}", self.static_ns).data or {}

    def recipe(self, recipe_id: int) -> dict | None:
        r = self.get(f"/data/wow/recipe/{recipe_id}", self.static_ns)
        return r.data if r.status == 200 else None


def _retry_wait(r: requests.Response, attempt: int) -> float:
    """Seconds to wait before retrying a 429/5xx: the server's Retry-After when it gives one in seconds (Blizzard
    sends it with 429s), else exponential; never over 30 s, so one house can't eat the run's time budget."""
    try:
        ra = float(r.headers.get("Retry-After", ""))
        if ra >= 0:
            return min(30.0, ra)
    except (TypeError, ValueError):
        pass
    return float(min(30, 2 ** (attempt + 1)))


def localized(value: Any, locale: str = "en_US") -> Any:
    """Static API fields are plain strings when locale= is passed, but tolerate the dict form too."""
    if isinstance(value, dict) and locale in value:
        return value[locale]
    return value
