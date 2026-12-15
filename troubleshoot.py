"""Suggest the next safe check for an authorized local printer."""
import argparse
import json
from pathlib import Path
import sys

FIELDS = ("power", "panel", "connection", "reachable", "queue", "test_page")
QUESTIONS = {
    "power": ("Is the printer powered on?", ("yes", "no", "unknown")),
    "panel": ("Does its display show an issue?", ("ready", "jam", "paper", "supplies", "other", "unknown")),
    "connection": ("How is it attached?", ("usb", "network", "unknown")),
    "reachable": ("Does the OS see it or the approved printer interface respond?", ("yes", "no", "unknown")),
    "queue": ("What does the print queue show?", ("paused", "stuck", "empty", "normal", "unknown")),
    "test_page": ("Did a permitted OS test page print?", ("pass", "fail", "not_tried", "unknown")),
}


def result(code, summary, *steps):
    return {"branch": code, "summary": summary, "suggested_checks": list(steps)}


def troubleshoot(data):
    if not isinstance(data, dict) or data.keys() - set(FIELDS):
        raise ValueError("expected an object with known observation fields")
    d = {name: data.get(name, "unknown") for name in FIELDS}
    if any(value not in QUESTIONS[name][1] for name, value in d.items()):
        raise ValueError("invalid observation value; see README")
    if d["power"] == "unknown":
        return result("confirm_power", "No power observation yet.", "Check for lights or a display on the intended printer.")
    if d["power"] == "no":
        return result("no_power", "Printer appears off.", "Check the accessible power connection and switch.",
                      "If power is still absent, record the model and escalate; do not disassemble it.")
    if d["panel"] != "ready":
        panel_steps = {
            "jam": ("paper_jam", "Printer reports a jam.", "Read the model's safe paper-jam instructions before touching the paper path."),
            "paper": ("paper_required", "Printer reports a paper issue.", "Confirm the selected tray, paper size, and paper supply."),
            "supplies": ("supplies_required", "Printer reports a supply issue.", "Check the displayed cartridge or toner warning and report the exact message."),
            "other": ("panel_error", "Printer reports another error.", "Record the exact display message and consult the printer's support documentation."),
            "unknown": ("confirm_panel", "No panel observation yet.", "Check the printer display or lights before changing software settings."),
        }
        return result(*panel_steps[d["panel"]])
    if d["connection"] == "unknown":
        return result("confirm_connection", "Connection type is unknown.", "Identify USB versus an authorized network connection.")
    if d["reachable"] != "yes":
        if d["connection"] == "usb":
            return result("usb_visibility", "Printer visibility is not confirmed.", "Check that the OS lists the intended USB printer.",
                          "Check the local USB cable and port without uninstalling drivers.")
        return result("network_visibility", "Network visibility is not confirmed.",
                      "Compare the printer address shown on its screen with its authorized queue or printer settings.",
                      "Use your organization's normal connection test; do not scan the network.")
    if d["test_page"] == "pass":
        return result("application_check", "Basic OS printing works.", "Check printer selection, page size, and settings in the affected application.",
                      "Try a small non-sensitive sample document if permitted.")
    if d["queue"] == "paused":
        return result("paused_queue", "Queue is paused.", "Confirm you selected the right queue and ask its owner before resuming a shared queue.")
    if d["queue"] == "stuck":
        return result("stuck_queue", "One or more jobs appear stuck.", "Record the displayed error and job status.",
                      "Only retry or cancel your own job if permitted; do not clear other users' jobs.")
    if d["queue"] == "unknown":
        return result("confirm_queue", "No queue observation yet.", "Open the local print queue and look for a paused state or visible error.")
    if d["test_page"] != "fail":
        return result("test_os", "Printer is visible with no known queue issue.", "Print a small OS test page only if authorized.")
    return result("escalate", "A permitted OS test page failed despite basic checks.",
                  "Record the exact error, queue, operating system, printer model, and connection type.",
                  "Send the findings to the printer owner or help desk; omit sensitive documents.")


def read(path):
    with path.open("rb") as f:
        raw = f.read(8193)
    if len(raw) > 8192:
        raise ValueError("input exceeds 8 KiB")
    return json.loads(raw)


def interview():
    answers = {}
    # Walk only as far as the evidence warrants.
    asks = {"confirm_power": "power", "confirm_panel": "panel", "confirm_connection": "connection",
            "usb_visibility": "reachable", "network_visibility": "reachable",
            "confirm_queue": "queue", "test_os": "test_page"}
    while (next_field := asks.get(troubleshoot(answers)["branch"])) and next_field not in answers:
        prompt, options = QUESTIONS[next_field]
        print(f"{prompt} [{'/'.join(options)}]", file=sys.stderr)
        while True:
            value = input().strip().lower() or "unknown"
            if value in options:
                answers[next_field] = value
                break
            print("Choose one of the listed values.", file=sys.stderr)
    return answers


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path)
    source.add_argument("--interactive", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    try:
        decision = troubleshoot(interview() if a.interactive else read(a.input))
    except (OSError, ValueError, EOFError, RecursionError) as exc:
        print(f"Cannot assess printer: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(decision, indent=2))
    else:
        print(decision["summary"])
        for number, step in enumerate(decision["suggested_checks"], 1):
            print(f"{number}. {step}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
