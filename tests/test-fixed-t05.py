#!/usr/bin/env python3
"""Frozen T05-F01..T05-F10 browser acceptance suite.

Runs on a real HTTP origin with real Chromium localStorage, not a mock.
Do not remove or weaken cases: evidence/fixed-tests.json is the contract.
"""
import copy
import functools
import json
import sys
import threading
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FIXED = json.loads((ROOT / "evidence/fixed-tests.json").read_text(encoding="utf-8"))
KEY = "studio.templates.v1"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def expect(condition, reason):
    if not condition:
        raise AssertionError(reason)


def stored(page):
    return page.evaluate("(key) => JSON.parse(localStorage.getItem(key) || '[]')", KEY)


def raw_storage(page):
    return page.evaluate("(key) => localStorage.getItem(key)", KEY)


def create(page, name="카드A", words="안녕하세요"):
    page.select_option("#bgMode", "solid")
    page.locator("#name").fill(name)
    page.locator("#words").fill(words)
    page.locator("#create").click()
    page.wait_for_function(
        "(name) => document.querySelector('#libraryStatus').textContent.includes('템플릿 저장 완료: ' + name)",
        arg=name,
    )


def button(page, template_name, action):
    row = page.locator("#list article").filter(has_text=template_name)
    expect(row.count() == 1, f"expected one row named {template_name}, got {row.count()}")
    row.get_by_role("button", name=action).click()


def import_json(page, content, success):
    page.locator("#json").set_input_files({
        "name": "import.json",
        "mimeType": "application/json",
        "buffer": content.encode("utf-8"),
    })
    expected = "JSON 복원 완료" if success else "기존 저장 데이터는 유지됩니다"
    page.wait_for_function(
        "(text) => document.querySelector('#libraryStatus').textContent.includes(text)",
        arg=expected,
    )


def check_01(page):
    create(page)
    data = stored(page)
    expect(len(data) == 1 and data[0]["name"] == "카드A" and data[0]["words"] == "안녕하세요", "created template or text not stored")
    expect(page.locator("#list article").count() == 1, "visible list count not 1")


def check_02(page):
    create(page)
    page.reload()
    expect(len(stored(page)) == 1, "template did not persist through reload")
    button(page, "카드A", "불러오기")
    page.wait_for_function("() => document.querySelector('#libraryStatus').textContent.includes('불러오기 완료')")
    expect(page.locator("#words").input_value() == "안녕하세요", "reloaded words mismatch")


def check_03(page):
    create(page)
    page.locator("#words").fill("수정완료")
    button(page, "카드A", "수정")
    page.wait_for_function("() => document.querySelector('#libraryStatus').textContent.includes('수정 완료')")
    page.reload()
    data = stored(page)
    expect(len(data) == 1 and data[0]["words"] == "수정완료", "updated text not persisted")


def check_04(page):
    create(page)
    button(page, "카드A", "삭제")
    page.wait_for_function("() => document.querySelector('#libraryStatus').textContent.includes('삭제 완료')")
    page.reload()
    expect(len(stored(page)) == 0 and page.locator("#list article").count() == 0, "deleted template returned")


def check_05(page):
    for name in ("카드A", "카드B", "카드C"):
        create(page, name, name + " 문구")
    data = stored(page)
    ids = [t["id"] for t in data]
    expect(len(data) == len(set(ids)) == 3 and all(ids), "count or stable IDs invalid")
    expect(page.locator("#list article").count() == 3, "UI count mismatch")


def check_06(page):
    create(page, "JSON복원", "복원 문구")
    backup = json.dumps({"version": 1, "templates": stored(page)}, ensure_ascii=False)
    button(page, "JSON복원", "삭제")
    page.wait_for_function("() => document.querySelector('#libraryStatus').textContent.includes('삭제 완료')")
    expect(len(stored(page)) == 0, "delete before import failed")
    import_json(page, backup, True)
    button(page, "JSON복원", "불러오기")
    page.wait_for_function("() => document.querySelector('#libraryStatus').textContent.includes('불러오기 완료')")
    expect(page.locator("#words").input_value() == "복원 문구", "restored words mismatch")


def invalid_import(page, text):
    create(page)
    before = raw_storage(page)
    import_json(page, text, False)
    expect(raw_storage(page) == before, "failed import modified browser storage")
    expect(len(stored(page)) == 1, "failed import modified template count")


def check_07(page):
    invalid_import(page, "{")


def check_08(page):
    invalid_import(page, '{"version":1,"templates":[{}]}')


def check_09(page):
    create(page)
    first = stored(page)[0]
    second = copy.deepcopy(first)
    second["name"] = "카드B"
    invalid_json = json.dumps({"version": 1, "templates": [first, second]}, ensure_ascii=False)
    before = raw_storage(page)
    import_json(page, invalid_json, False)
    expect(raw_storage(page) == before, "duplicate IDs damaged saved template")


def check_10(page):
    create(page)
    before = raw_storage(page)
    page.evaluate("""() => {
      const original = Storage.prototype.setItem;
      Storage.prototype.setItem = function (k, v) {
        if (k === 'studio.templates.v1') throw new DOMException('quota', 'QuotaExceededError');
        return original.call(this, k, v);
      };
    }""")
    page.locator("#name").fill("카드B")
    page.locator("#words").fill("새 문구")
    page.locator("#create").click()
    page.wait_for_function("() => document.querySelector('#libraryStatus').textContent.includes('템플릿 저장 실패')")
    expect(raw_storage(page) == before, "quota error changed prior stored data")
    page.reload()
    expect(len(stored(page)) == 1 and stored(page)[0]["name"] == "카드A", "quota error lost prior template")


TESTS = {
    "T05-F01": check_01,
    "T05-F02": check_02,
    "T05-F03": check_03,
    "T05-F04": check_04,
    "T05-F05": check_05,
    "T05-F06": check_06,
    "T05-F07": check_07,
    "T05-F08": check_08,
    "T05-F09": check_09,
    "T05-F10": check_10,
}


def main():
    expected_ids = [case["id"] for case in FIXED["cases"]]
    if len(expected_ids) != 10 or len(set(expected_ids)) != 10 or set(expected_ids) != set(TESTS):
        raise SystemExit("Fixed test contract mismatch; refusing to run altered test set")
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/index.html"
    results = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
            try:
                for test_id in expected_ids:
                    context = browser.new_context()
                    page = context.new_page()
                    page.on("dialog", lambda d: d.accept())
                    try:
                        page.goto(base, wait_until="load", timeout=20000)
                        page.wait_for_function("() => typeof busy !== 'undefined' && busy === false")
                        TESTS[test_id](page)
                        results.append({"id": test_id, "status": "PASS", "detail": ""})
                    except Exception as exc:
                        results.append({"id": test_id, "status": "FAIL", "detail": str(exc)[:1200]})
                    finally:
                        context.close()
            finally:
                browser.close()
    finally:
        server.shutdown()
    passed = sum(row["status"] == "PASS" for row in results)
    report = {
        "suite": "T05 frozen 10 (real Chromium HTTP origin, real localStorage)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "passed": passed, "failed": len(results) - passed,
        "error_rounds": 1 if passed < 10 else 0,
        "results": results,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    output = ROOT / "tests" / "fixed-results.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if passed == 10 else 1


if __name__ == "__main__":
    sys.exit(main())
