"""Task 5 fixed tests: actual Chromium controls and canvas, fresh context per case."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASELINE = {
    "id": "task5-baseline", "name": "Task 5 baseline", "words": "A",
    "size": 72, "color": "#ffffff", "x": 50, "y": 80,
    "ratio": "1:1", "width": 1080, "height": 1080,
    "image": "", "backgroundMode": "solid", "backgroundColor": "#20211e",
}
CASES = [
    ("T05-F01", "words", "B", ("undo",), "A"),
    ("T05-F02", "words", "B", ("undo", "redo"), "B"),
    ("T05-F03", "size", "100", ("undo",), "72"),
    ("T05-F04", "color", "#ff0000", ("undo",), "#ffffff"),
    ("T05-F05", "x", "20", ("undo",), "50"),
    ("T05-F06", "ratio", "9:16", ("undo",), "1:1"),
    ("T05-F07", "ratio", "4:5", ("undo", "redo"), "4:5"),
    ("T05-F08", "words", "B", ("C", "undo", "undo"), "A"),
    ("T05-F09", "words", "B", ("undo", "C"), "C"),
    ("T05-F10", None, None, (), None),
]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def canvas(page):
    return page.locator("#canvas").evaluate("(c) => c.toDataURL()")


def controls(page, field):
    result = {"value": page.locator("#" + field).input_value()}
    if field == "size":
        result["label"] = page.locator("#sizeOut").inner_text()
    if field == "x":
        result["number"] = page.locator("#xNum").input_value()
        result["label"] = page.locator("#xPx").inner_text()
    if field == "ratio":
        for key in ("width", "height", "resolution", "device"):
            result[key] = page.locator("#" + key).input_value()
        result["canvas_dimensions"] = page.locator("#canvas").evaluate(
            "(c) => [c.width, c.height]"
        )
        result["label"] = page.locator("#dimensions").inner_text()
    return result


def edit(page, field, value):
    field_control = page.locator("#" + field)
    if field == "ratio":
        field_control.select_option(value)
    else:
        field_control.fill(value)
        field_control.blur()


def run_case(browser, url, spec):
    case_id, field, value, operations, expected = spec
    context = browser.new_context()
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    actual = {}
    try:
        if field:
            # Install an initial template before opening the page, then load it
            # through the normal UI. Initial state must not create a history entry.
            seed = json.dumps([BASELINE], ensure_ascii=False)
            page.add_init_script(
                "localStorage.setItem('studio.templates.v1', " + json.dumps(seed) + ");"
            )
        page.goto(url)
        if field:
            page.locator("#list article").get_by_role("button", name="불러오기").click()
            page.wait_for_function("document.getElementById('status').textContent.includes('불러오기 완료')")
        undo = page.locator("#undo")
        redo = page.locator("#redo")
        require(undo.is_disabled() and redo.is_disabled(), "Initial history is not empty")
        if not field:
            actual = {"undo_disabled": undo.is_disabled(), "redo_disabled": redo.is_disabled()}
        else:
            initial = controls(page, field)
            require(initial["value"] == str(BASELINE[field]), "Incorrect initial control state")
            baseline_canvas = canvas(page)
            snapshots = {str(BASELINE[field]): baseline_canvas}
            edit(page, field, value)
            snapshots[value] = canvas(page)
            require(snapshots[value] != baseline_canvas, "Edit did not change actual canvas")
            require(undo.is_enabled() and redo.is_disabled(), "Incorrect history after edit")
            for operation in operations:
                if operation in ("undo", "redo"):
                    button = page.locator("#" + operation)
                    require(button.is_enabled(), operation + " unexpectedly disabled")
                    button.click()
                else:
                    edit(page, field, operation)
                    snapshots[operation] = canvas(page)
                    require(snapshots[operation] != baseline_canvas, "New edit did not change canvas")
            actual = controls(page, field)
            actual.update({
                "undo_disabled": undo.is_disabled(),
                "redo_disabled": redo.is_disabled(),
                "canvas_matches_expected": canvas(page) == snapshots[expected],
            })
            require(actual["value"] == expected, "Expected value " + expected)
            require(actual["canvas_matches_expected"], "Restored preview pixels differ")
            if field == "size":
                require(actual["label"] == expected + " px", "Font size label not restored")
            if field == "x":
                require(actual["number"] == expected and actual["label"] == "540 px (목표)",
                        "Horizontal position controls not restored")
            if field == "ratio":
                w, h = {"1:1": (1080, 1080), "4:5": (1080, 1350)}[expected]
                require(actual["width"] == str(w) and actual["height"] == str(h)
                        and actual["resolution"] == f"{w}x{h}"
                        and actual["canvas_dimensions"] == [w, h]
                        and actual["label"] == f"{w} × {h} px",
                        "Resolution controls or canvas dimensions not restored")
            if case_id in ("T05-F01", "T05-F03", "T05-F04", "T05-F05", "T05-F06", "T05-F08"):
                require(actual["undo_disabled"] and not actual["redo_disabled"],
                        "History at initial state is incorrect")
            if case_id in ("T05-F02", "T05-F07", "T05-F09"):
                require(not actual["undo_disabled"] and actual["redo_disabled"],
                        "Redo must be disabled at the current branch tip")
        require(not errors, "Browser exceptions: " + "; ".join(errors))
        return {"id": case_id, "result": "PASS", "actual": actual}
    except Exception as exc:
        return {"id": case_id, "result": "FAIL", "actual": actual, "error": str(exc),
                "browser_errors": errors}
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chromium", default=os.getenv("CHROMIUM_PATH"),
                        help="Optional installed Chromium executable; defaults to Playwright's Chromium.")
    args = parser.parse_args()
    start = datetime.now(timezone.utc).isoformat()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            options = {"executable_path": args.chromium} if args.chromium else {}
            browser = p.chromium.launch(**options)
            try:
                results = [run_case(browser, f"http://127.0.0.1:{server.server_port}/", spec)
                           for spec in CASES]
                version = browser.version
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
    passed = sum(r["result"] == "PASS" for r in results)
    print(json.dumps({"start_utc": start, "end_utc": datetime.now(timezone.utc).isoformat(),
                      "chromium_version": version, "passed": passed, "total": len(results),
                      "results": results}, ensure_ascii=False, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
