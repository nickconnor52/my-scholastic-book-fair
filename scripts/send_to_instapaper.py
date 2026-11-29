#!/usr/bin/env python3
"""Send queued picks to Instapaper with their real titles.

The weekly curation task adds picks to queue.json. This script posts each one
to Instapaper's Simple API, then moves it to sent_log.json. Anything that fails
stays in the queue so the next run retries it.

Needs INSTAPAPER_USERNAME and INSTAPAPER_PASSWORD in the environment.
Set DRY_RUN=1 to print what would be sent without calling Instapaper.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "queue.json"
SENT_LOG = ROOT / "sent_log.json"
API_URL = "https://www.instapaper.com/api/add"

# Instapaper Simple API status codes
STATUS_TEXT = {
    201: "added",
    400: "bad request (missing or invalid URL)",
    403: "invalid username or password",
    500: "Instapaper service error",
}


def load(path, default):
    if path.exists():
        return json.loads(path.read_text())
    return default


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def add_to_instapaper(username, password, url, title):
    params = {"username": username, "password": password, "url": url}
    if title:
        params["title"] = title
    body = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(API_URL, data=body, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        # Network trouble: report it as a failure so the item stays queued
        # and everything sent so far still gets logged.
        print(f"network error: {err}")
        return None


def main():
    dry_run = os.environ.get("DRY_RUN") == "1"
    username = os.environ.get("INSTAPAPER_USERNAME", "")
    password = os.environ.get("INSTAPAPER_PASSWORD", "")
    if not dry_run and not (username and password):
        sys.exit("INSTAPAPER_USERNAME and INSTAPAPER_PASSWORD must be set (add them as repo secrets).")

    queue = load(QUEUE, {"items": []})
    sent_log = load(SENT_LOG, {"items": []})
    pending = queue.get("items", [])
    if not pending:
        print("Queue is empty.")
        return

    already = {entry["url"] for entry in sent_log["items"]}
    remaining, failures = [], 0

    for i, item in enumerate(pending):
        url, title = item["url"].strip(), (item.get("title") or "").strip()
        if url in already and not item.get("resend"):
            print(f"skip (already sent): {title or url}")
            continue
        if dry_run:
            print(f"[dry run] would add: {title} -> {url}")
            remaining.append(item)
            continue

        status = add_to_instapaper(username, password, url, title)
        if status == 201:
            print(f"added: {title}")
            entry = {k: v for k, v in item.items() if k != "resend"}
            entry["sent_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            sent_log["items"].append(entry)
            already.add(url)
        else:
            failures += 1
            print(f"FAILED ({status}: {STATUS_TEXT.get(status, 'unexpected')}): {title} -> {url}")
            remaining.append(item)
            if status == 403:
                print("Stopping: credentials were rejected.")
                remaining.extend(pending[i + 1:])
                break

    if not dry_run:
        save(QUEUE, {"items": remaining})
        save(SENT_LOG, sent_log)
    if failures:
        sys.exit(f"{failures} item(s) failed; they stay in queue.json for the next run.")


if __name__ == "__main__":
    main()
