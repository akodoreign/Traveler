"""Persist user-directed retry limits without treating blocked quests as complete."""
import hashlib
import json
import os
import re
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_art", "preview", "chase")
REGISTRY = os.path.join(ROOT, "verified-broken.json")
LIMIT = 4


def load():
    if not os.path.exists(REGISTRY):
        return {"side": {}, "story": {}, "sources": {}}
    with open(REGISTRY, encoding="utf-8") as source:
        return json.load(source)


def save(data):
    os.makedirs(os.path.dirname(REGISTRY), exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=os.path.dirname(REGISTRY),
                                     delete=False) as target:
        name = target.name
        json.dump(data, target, indent=2, ensure_ascii=False)
        target.write("\n")
    try:
        os.replace(name, REGISTRY)
    finally:
        if os.path.exists(name):
            os.remove(name)


def sync_side(data, road, path):
    """Count tracking starts once, continuing from the last complete log line."""
    if not os.path.isfile(path):
        return
    with open(path, "rb") as source:
        raw = source.read()
    fingerprint = hashlib.sha256(raw[:256]).hexdigest() if len(raw) >= 256 else ""
    cursor = data["sources"].get(road, {})
    if len(raw) < cursor.get("offset", 0) or (fingerprint and cursor.get("fingerprint")
                                               and fingerprint != cursor["fingerprint"]):
        cursor = {}
    offset = cursor.get("offset", 0)
    end = raw.rfind(b"\n", offset)
    if end < offset:
        return
    lines = raw[offset:end + 1].decode("utf-8", errors="replace").splitlines()
    quests = data["side"].setdefault(road, {})
    current = cursor.get("quest")
    location = cursor.get("location", "")
    for line in lines:
        tracking = re.search(r"\[RT\] CHASE QUEST tracking (\d+)", line)
        if tracking:
            current = tracking[1]
            quest = quests.setdefault(current, {"attempts": 0, "completed": False})
            quest["attempts"] += 1
            if location:
                quest["last_location"] = location
            quest.setdefault("last_location", "not recorded")
            quest.setdefault("last_goal", "not recorded")
            quest["evidence"] = os.path.normpath(path)
            continue
        map_match = re.search(r"\[RT\] CHASE MAP (M\d+)", line)
        pos_match = re.search(r"\[RT\] BOT at (M\d+) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) y", line)
        ask_match = re.search(r"\[RT\] CHASE ASK .*?\| on (M\d+) at (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)", line)
        if ask_match:
            location = "%s %s %s" % ask_match.groups()
        elif pos_match:
            location = "%s %.1f %.1f" % (pos_match[1], float(pos_match[2]) / 2, float(pos_match[3]) / 2)
        elif map_match:
            location = map_match[1]
        if not current:
            continue
        quest = quests[current]
        goal = re.search(r"\[RT\] CHASE GOAL (.+)", line)
        if goal:
            quest["last_goal"] = goal[1]
        if ask_match or pos_match or map_match:
            quest["last_location"] = location
        completed = re.search(r"\[RT\] CHASE QUESTDONE (\d+) \(completion flag set\)", line)
        if completed and completed[1] == current:
            quest["completed"] = True
        broken = re.search(r"\[RT\] CHASE QUESTBROKEN (\d+)(.*)", line)
        if broken and broken[1] == current:
            quest["last_result"] = "blocked" + broken[2]
    data["sources"][road] = {"offset": end + 1, "fingerprint": fingerprint,
                             "quest": current, "location": location}


def blocked_side(data, road):
    return {int(qid) for qid, record in data["side"].get(road, {}).items()
            if record["attempts"] >= LIMIT and not record.get("completed")}


def block_story(data, road, goal, location, reason, attempts=None):
    record = {"goal": goal, "last_location": location, "reason": reason}
    if attempts is not None:
        record["attempts"] = attempts
    data["story"].setdefault(road, {})[goal] = record


def blocked_story(data, road, goal):
    return data["story"].get(road, {}).get(goal)


def blocked_goal(data, road, lines):
    for line in lines:
        goal = re.search(r"\[RT\] CHASE GOAL (M\d+ -?\d+(?:\.\d+)? -?\d+(?:\.\d+)?)", line)
        if goal and blocked_story(data, road, goal[1]):
            return goal[1]
    return None
