"""The only file that can put something into Buffer. Key: GitHub secret BUFFER_API_KEY."""
import datetime as D
import json
import os
import urllib.error
import urllib.request

API = "https://api.buffer.com"
CHANNEL = "6b0d8db68541f09ecbf6e592"         # Nature Frontiers SA, Facebook page. Never any other page.


class Problem(Exception):
    pass


def ask(query, variables=None):
    key = os.environ.get("BUFFER_API_KEY", "").strip()
    if not key:
        raise Problem("no Buffer key")
    req = urllib.request.Request(API, method="POST", data=json.dumps({"query": query, "variables": variables or {}}).encode(), headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "nf-backup/1"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            body = json.load(r)
    except urllib.error.HTTPError as e:
        raise Problem(f"code {e.code} {e.read(300).decode(errors='replace')}".replace(key, "***"))
    except Exception as e:
        raise Problem(type(e).__name__)
    if body.get("errors"):
        raise Problem(str(body["errors"][0].get("message"))[:300].replace(key, "***"))
    return body["data"]


def organization():
    """The Buffer organization that holds the page. Stops if the page is not there."""
    for o in ask("query { account { organizations { id } } }")["account"]["organizations"]:
        got = ask("query($i: ChannelsInput!) { channels(input: $i) { id service } }", {"i": {"organizationId": o["id"]}})
        if any(c["id"] == CHANNEL and c["service"] == "facebook" for c in got["channels"]):
            return o["id"]
    raise Problem("the page Nature Frontiers SA is not in this Buffer account")


def when(text):
    return D.datetime.fromisoformat(text.replace("Z", "+00:00"))


def posts(org, statuses, start=None, end=None):
    """Posts of this page, also those made by other apps once they are live."""
    flt = {"channelIds": [CHANNEL], "status": statuses}
    if start or end:
        flt["dueAt"] = {k: v.astimezone(D.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") for k, v in (("start", start), ("end", end)) if v}
    out, after = [], None
    for _ in range(5):
        d = ask("""query($i: PostsInput!, $a: String) { posts(first: 100, after: $a, input: $i) {
                   edges { node { id status text dueAt sentAt error { message } } } pageInfo { hasNextPage endCursor } } }""",
                {"i": {"organizationId": org, "filter": flt}, "a": after})["posts"]
        out += [e["node"] for e in d["edges"]]
        if not d["pageInfo"]["hasNextPage"]:
            return out
        after = d["pageInfo"]["endCursor"]
    return out


def create(text, video_url, at, draft):
    """Book one Reel, or save it as a draft that Buffer never posts by itself. -> post id"""
    d = ask("""mutation($i: CreatePostInput!) { createPost(input: $i) { __typename
               ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }""",
            {"i": {"channelId": CHANNEL, "text": text, "schedulingType": "automatic", "mode": "customScheduled",
                   "dueAt": at.astimezone(D.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "saveToDraft": bool(draft), "aiAssisted": True,
                   "assets": [{"video": {"url": video_url}}], "metadata": {"facebook": {"type": "reel"}}}})["createPost"]
    if "post" not in d:
        raise Problem(d.get("message", "Buffer refused the post"))
    want = "draft" if draft else "scheduled"
    if d["post"]["status"] != want:
        ask("mutation($i: DeletePostInput!) { deletePost(input: $i) { __typename } }", {"i": {"id": d["post"]["id"]}})
        raise Problem(f"Buffer saved it as {d['post']['status']}, not {want}; it was removed")
    return d["post"]["id"]
