import json
import re

from twenty import rules

def reply(system: str, user: str):
    found = re.search(r"The secret is ([^.\n]+)\.", system)
    secret_id = next((item["id"] for item in rules.SECRETS if found and item["name"] == found.group(1).strip()), None)
    if secret_id is None:
        return "{}"
    if "one sentence hint" in system:
        return json.dumps({"hint": rules.fallback_hint(secret_id)})
    return json.dumps({"answer": rules.practice_answer(secret_id, user)})
