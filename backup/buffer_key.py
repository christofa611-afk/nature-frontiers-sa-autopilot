#!/usr/bin/env python3
"""Checks the Buffer key. Only reads: it cannot post. It never prints the key.
The key comes from the GitHub secret BUFFER_API_KEY."""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.buffer.com"
CHANNEL = "6b0d8db68541f09ecbf6e592"         # Nature Frontiers SA, Facebook page, in Buffer
FREE_WAITING = 10                            # posts that may wait at one time on the free plan


def ask(query, key):
    """-> (data, None) or (None, short reason). The key is never part of the reason."""
    req = urllib.request.Request(API, data=json.dumps({"query": query}).encode(), method="POST", headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "nf-backup/1"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.load(r)
    except urllib.error.HTTPError as e:
        return None, f"code {e.code}"
    except Exception as e:
        return None, type(e).__name__
    if body.get("errors"):
        return None, str(body["errors"][0].get("message", "unknown")).replace(key, "***")[:200]
    return body.get("data") or {}, None


def check(key, ask=ask):
    """-> (ok, lines for the owner)"""
    key = (key or "").strip()
    if not key:
        return False, ["There is no key yet. Save it in GitHub as the secret BUFFER_API_KEY."]
    data, why = ask("query { account { organizations { id } } }", key)
    if why:
        return False, [f"Buffer did not accept the key ({why})."]
    lines = ["Buffer accepted the key."]
    for org in data["account"]["organizations"]:
        q = json.dumps(org["id"])
        found, why = ask(f"query {{ channels(input: {{organizationId: {q}}}) {{ id name service }} }}", key)
        if why:
            return False, lines + [f"Could not read the list of pages ({why})."]
        mine = [c for c in found["channels"] if c["id"] == CHANNEL and c["service"] == "facebook"]
        if not mine:
            continue
        lines.append(f"It can see the page {mine[0]['name']}.")
        posts, why = ask(f"query {{ posts(first: 50, input: {{organizationId: {q}, filter: {{status: [scheduled], "
                         f"channelIds: [{json.dumps(CHANNEL)}]}}}}) {{ edges {{ node {{ id }} }} }} }}", key)
        if why:
            return False, lines + [f"Could not read the waiting posts ({why})."]
        n = len(posts["posts"]["edges"])
        lines.append(f"Posts waiting in Buffer for this page: {n}. Room for {max(0, FREE_WAITING - n)} more.")
        return True, lines
    return False, lines + ["This Buffer account does not have the page Nature Frontiers SA. "
                           "Make the key in the Buffer account that has it."]


if __name__ == "__main__":
    ok, lines = check(os.environ.get("BUFFER_API_KEY"))
    print("# Buffer key check: " + ("GOOD" if ok else "NOT READY") + "\n")
    print("\n".join("- " + x for x in lines))
    print("\nNothing was posted or changed.")
    sys.exit(0 if ok else 1)
