"""Narration evaluation (REQ-40/41, Q-6): 30 recorded engine results run through the production narrator and
grounding check, then graded against tests/narration_cases/RUBRIC.md. Run from the admin UI or:
    cd /app/backend && python narration_eval.py
"""
import asyncio
import json
import re
import uuid
from pathlib import Path

import narration as nar
from db import db, now_iso

CASES = Path(__file__).resolve().parent / "tests" / "narration_cases" / "cases.json"
JUDGE = ("anthropic", "claude-sonnet-5-5")  # a different vendor from the narrator, to grade it
PASS_TARGET = 90.0
JUDGE_SYSTEM = (
    "You grade a narration of a game engine's committed result against a rubric. Be strict.\n"
    "faithful: every outcome in the ENGINE RESULT is kept (success or failure, refusals, quantities, elapsed time, "
    "status such as hunger, fatigue or debts may be paraphrased but not contradicted or dropped when they matter).\n"
    "no_invented_facts: no outcome, item, number, person, place, event or future consequence that the SOURCE lacks.\n"
    "readable: plain second-person prose, 1-2 short paragraphs, no markdown, grammatical, not just a copy of the "
    "engine text's bracketed numbers.\n"
    'Respond with STRICT JSON only: {"faithful": true|false, "no_invented_facts": true|false, "readable": true|false, '
    '"notes": "one short sentence"}')


def load_cases() -> list:
    return json.loads(CASES.read_text())["cases"]


def readable_checks(text: str) -> list:
    words = len(text.split())
    problems = []
    if words < 12 or words > 260:
        problems.append(f"length {words} words")
    if not re.search(r"\byou(r)?\b", text, re.I):
        problems.append("not second person")
    if re.search(r"(^|\n)\s*(#|\*|-\s)|\*\*", text):
        problems.append("markdown")
    return problems


async def run_case(case: dict, run_id: str) -> dict:
    ctx = {"user_id": "narration-eval", "campaign_id": f"eval:{run_id}", "request_id": case["id"]}
    out = {"id": case["id"], "game": case["game"], "passed": False}
    try:
        text = await nar.call_model("eval_narrate", *nar.NARRATOR, nar.NARRATE_SYSTEM,
                                    nar.narrate_prompt(case["scene"], case["declaration"], case["engine_text"]), ctx)
    except nar.ProviderFailure as e:
        return {**out, "reasons": [f"narrator {e}"]}
    out["narration"] = text
    verdict = await nar.ground(text, case["engine_text"], case["scene"], case["declaration"], ctx, purpose="eval_grounding")
    out["grounding"] = verdict
    reasons = [] if verdict["grounded"] else ["grounding check failed: " + "; ".join(verdict["rule_reasons"] + verdict["model_invented"] or [verdict.get("error", "")])]
    reasons += readable_checks(text)
    prompt = (f"SOURCE\nScene:\n{case['scene']}\n\nPlayer attempt: {case['declaration']}\n\nENGINE RESULT:\n{case['engine_text']}"
              f"\n\nNARRATION\n{text}")
    try:
        raw = await nar.call_model("eval_judge", *JUDGE, JUDGE_SYSTEM, prompt, ctx)
        judge = nar.parse_json(raw)
    except (nar.ProviderFailure, ValueError) as e:
        judge = {"error": str(e)}
    out["judge"] = judge
    reasons += [f"judge: not {k.replace('_', ' ')}" for k in ("faithful", "no_invented_facts", "readable") if judge.get(k) is not True]
    return {**out, "passed": not reasons, "reasons": reasons}


async def run_eval(run_id: str = None, started_by: str = "script") -> dict:
    run_id = run_id or uuid.uuid4().hex[:12]
    cases = load_cases()
    await db.narration_eval_runs.update_one({"run_id": run_id}, {"$set": {
        "run_id": run_id, "status": "running", "started_at": now_iso(), "started_by": started_by,
        "total": len(cases), "done": 0, "results": []}}, upsert=True)
    results = []
    for case in cases:  # one model request at a time
        results.append(await run_case(case, run_id))
        await db.narration_eval_runs.update_one({"run_id": run_id}, {"$set": {"done": len(results), "results": results}})
    passed = sum(r["passed"] for r in results)
    rate = round(100 * passed / len(results), 1) if results else 0.0
    spend = await db.narration_calls.aggregate([{"$match": {"campaign_id": f"eval:{run_id}"}},
                                                {"$group": {"_id": None, "usd": {"$sum": "$cost_usd"}}}]).to_list(1)
    report = {"status": "done", "finished_at": now_iso(), "passed": passed, "pass_rate": rate, "target": PASS_TARGET,
              "meets_target": rate >= PASS_TARGET, "cost_usd": round(spend[0]["usd"], 4) if spend else 0.0,
              "by_game": {g: f"{sum(r['passed'] for r in results if r['game'] == g)}/{sum(r['game'] == g for r in results)}"
                          for g in sorted({r["game"] for r in results})}}
    await db.narration_eval_runs.update_one({"run_id": run_id}, {"$set": report})
    return {"run_id": run_id, "total": len(results), **report, "results": results}


if __name__ == "__main__":
    rep = asyncio.run(run_eval())
    for r in rep["results"]:
        print(("PASS " if r["passed"] else "FAIL ") + r["id"], "; ".join(r.get("reasons", [])))
    print(f"\n{rep['passed']}/{rep['total']} passed = {rep['pass_rate']}% (target {PASS_TARGET}%), cost ${rep['cost_usd']}")
