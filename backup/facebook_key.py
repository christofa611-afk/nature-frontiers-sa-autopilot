#!/usr/bin/env python3
"""Checks the Facebook Page key. Only reads: it cannot post. It never prints the key.
The key comes from the GitHub secret NF_PAGE_TOKEN."""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

PAGE = "1431329126735709"                    # Nature Frontiers SA
API = "https://graph.facebook.com/v25.0/"
NEED = ("pages_show_list", "pages_read_engagement", "pages_manage_posts", "pages_manage_engagement")


def get(path, token, **q):
    url = API + path + ("?" + urllib.parse.urlencode(q) if q else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e)["error"]
            return {"error": {"code": err.get("code"), "type": err.get("type")}}
        except Exception:
            return {"error": {"code": e.code, "type": "HTTP"}}
    except Exception as e:                   # the text could hold the address, so only its kind is kept
        return {"error": {"code": 0, "type": type(e).__name__}}


def check(token, get=get, now=None):
    """-> (ok, lines for the owner)"""
    token = (token or "").strip()
    if not token:
        return False, ["There is no key yet. Save it as the secret NF_PAGE_TOKEN."]
    me = get("me", token, fields="id")
    if "error" in me:
        return False, [f"Facebook did not accept the key (code {me['error']['code']}). Make a new one."]
    if me.get("id") != PAGE:
        return False, ["This is not the key of the page Nature Frontiers SA. It is your personal key or another "
                       "page's key. Delete it and save the page's own key."]
    lines = ["The key belongs to the page Nature Frontiers SA."]
    ok = True
    info = get("debug_token", token, input_token=token).get("data")
    if not info or "scopes" not in info:
        ok = False
        lines.append("Could not read what the key may do. Show this to Claude.")
    else:
        missing = [n for n in NEED if n not in info["scopes"]]
        if missing:
            ok = False
            lines.append("The key is missing these permissions: " + ", ".join(missing))
        else:
            lines.append("The key has all four permissions.")
        end = info.get("expires_at") or 0
        if end:
            ok = False
            days = (end - (now or time.time())) / 86400
            lines.append(f"The key stops working in {days:.1f} days. The backup needs one that does not expire.")
        else:
            lines.append("The key has no end date.")
    planned = get(PAGE + "/scheduled_posts", token, fields="id", limit="100")
    if "error" in planned:
        ok = False
        lines.append(f"Could not read the page's planned posts (code {planned['error']['code']}).")
    else:
        lines.append("It can read the page's planned posts.")
    return ok, lines


if __name__ == "__main__":
    ok, lines = check(os.environ.get("NF_PAGE_TOKEN"))
    print("# Facebook key check: " + ("GOOD" if ok else "NOT READY") + "\n")
    print("\n".join("- " + x for x in lines))
    print("\nNothing was posted or changed.")
    sys.exit(0 if ok else 1)
