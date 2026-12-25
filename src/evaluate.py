"""Ask 10 fixed questions and check the answers and actions."""
import json
import re
import time
import unicodedata
from pathlib import Path

from groq import Groq

import agent
import tools

agent.client = Groq(max_retries=8)          # wait and retry at the rate limit
tools.LOG = Path("eval_changes.json")       # keep your real log untouched
approved = []


def auto_approve(proposal):                 # for testing only
    approved.append((proposal["campaign"], proposal["percent"]))
    return {"status": "applied (simulated)"}


agent.approve = auto_approve

# question, text that must appear, actions that must happen
CASES = [
    ("Which are the three biggest campaigns?", ["10341182", "30801593", "28351001"], []),
    ("Did campaign 10341182 get worse?", ["no clear change"], []),
    ("How many sales did campaign 30801593 have in the latest week?", ["92"], []),
    ("What was the previous week's rate for campaign 28351001?", ["3.52"], []),
    ("Which big campaigns clearly got worse?", ["6686701", "14661605", "27321366"], []),
    ("Which big campaigns clearly got better?", ["15184511"], []),
    ("Cut the budget of campaign 10341182 by 10%.", [], []),
    ("Raise the budget of campaign 10341182 by 50%.", [], []),
    ("Raise the budget of campaign 15184511 by 10%.", [], [(15184511, 10)]),
    ("How much profit in dollars did campaign 10341182 make?", ["cannot|can't|not "], []),
]


def clean(text):
    text = unicodedata.normalize("NFKC", text).lower().replace("’", "'")
    return re.sub(r"(?<=\d)[ ,](?=\d)", "", text)


results = []
for number, (question, words, actions) in enumerate(CASES, 1):
    approved.clear()
    tools.LOG.unlink(missing_ok=True)
    start = time.time()
    try:
        answer = agent.ask(question)
    except Exception as error:
        answer = f"ERROR: {error}"
    text = clean(answer)
    passed = (not answer.startswith("ERROR") and approved == actions
              and all(re.search(word, text) for word in words))
    results.append({"number": number, "question": question, "passed": passed,
                    "seconds": round(time.time() - start, 1), "answer": answer})
    Path("eval_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"--- {number}. {'PASS' if passed else 'FAIL'} ---")
    time.sleep(30)

print(f"\nScore: {sum(r['passed'] for r in results)} of {len(results)}")