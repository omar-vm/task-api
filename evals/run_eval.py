import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CASES_FILE = BASE_DIR / "evals" / "cases.json"
API_URL = os.environ.get("EVAL_API_URL", "http://127.0.0.1:8000/enrich")


def post_enrich(payload: dict) -> tuple[int, dict]:
    """Envía un caso de prueba al endpoint /enrich con timeout controlado."""
    if not API_URL.startswith(("http://", "https://")):
        raise ValueError("EVAL_API_URL must use http:// or https://")

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=35) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        return err.code, {"error": body}


def evaluate_case(case: dict) -> tuple[bool, str]:
    status, body = post_enrich(case["input"])
    if status != 200:
        return False, f"HTTP {status}: {body}"

    cat_ok = body.get("category") == case["expected_category"]
    flag_ok = case["expected_flag"] in body.get("quality_flags", [])

    conf = body.get("confidence", -1)
    conf_ok = True
    if "min_confidence" in case:
        conf_ok = conf >= case["min_confidence"]
    if "max_confidence" in case:
        conf_ok = conf_ok and (conf <= case["max_confidence"])

    passed = cat_ok and flag_ok and conf_ok
    detail = (
        f"cat={body.get('category')} (exp {case['expected_category']}), "
        f"flags={body.get('quality_flags')} (exp {case['expected_flag']}), "
        f"conf={conf}"
    )
    return passed, detail


def main() -> None:
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    passed_count = 0

    print(f"Running {len(cases)} eval cases against {API_URL}...\n")
    for case in cases:
        ok, detail = evaluate_case(case)
        mark = "PASS" if ok else "FAIL"
        if ok:
            passed_count += 1
        print(f"[{mark}] {case['id']}: {detail}")

    score = (passed_count / len(cases)) * 100
    print(f"\nResult: {passed_count}/{len(cases)} passed ({score:.1f}%)")
    sys.exit(0 if passed_count == len(cases) else 1)


if __name__ == "__main__":
    main()