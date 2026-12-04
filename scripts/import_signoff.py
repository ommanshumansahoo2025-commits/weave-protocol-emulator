"""Import the three result archives from one successful Tiny Tapeout workflow."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"


def checked_cases(archive, destination):
    root = ET.fromstring(archive.read("results.xml"))
    cases = list(root.iter("testcase"))
    if not cases or any(case.find(tag) is not None for case in cases
                        for tag in ("failure", "error", "skipped")):
        raise ValueError(f"Incomplete test results in {archive.filename}")
    for case in cases:
        if "file" in case.attrib:
            case.set("file", "test/" + Path(case.get("file")).name)
    ET.ElementTree(root).write(REPORTS / destination, encoding="utf-8")
    return len(cases)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("submission", "precheck", "gate_tests"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with ZipFile(args.submission) as layout:
        origin = json.loads(layout.read("tt_submission/commit_id.json"))
        pdk = json.loads(layout.read("tt_submission/pdk.json"))
        config = json.loads(layout.read("tt_submission/resolved.json"))
        metrics_text = layout.read("tt_submission/stats/metrics.csv").decode()
        metrics = {row["Metric"]: row["Value"] for row in csv.DictReader(io.StringIO(metrics_text))}
        gds_digest = sha256(layout.read("tt_submission/tt_um_weave.gds"))
        for path in (ROOT / "src").glob("*.v"):
            if path.read_text() != layout.read("src/"+path.name).decode().replace("\r\n", "\n"):
                raise ValueError(f"RTL differs from the hardened version: {path.name}")
    with ZipFile(args.precheck) as checks, ZipFile(args.gate_tests) as gates:
        prechecks = checked_cases(checks, "precheck-results.xml")
        gate_tests = checked_cases(gates, "gate-results.xml")
    report = {
        "state": "pass", "gds": True, "precheck": True, "gate_level_simulation": True,
        "workflow": origin["workflow_url"], "hardened_commit": origin["commit"],
        "pdk": pdk["PDK"], "pdk_commit": pdk["PDK_VERSION"], "librelane": pdk["FLOW_VERSION"],
        "precheck_cases": prechecks, "gate_level_cases": gate_tests,
        "gds_sha256": gds_digest, "submission_archive_sha256": sha256(args.submission.read_bytes()),
        "clock_period_ns": float(config["CLOCK_PERIOD"]),
        "die_bbox_um": [float(v) for v in metrics["design__die__bbox"].split()],
        "standard_cell_utilization": float(metrics["design__instance__utilization__stdcell"]),
        "worst_setup_slack_ns": float(metrics["timing__setup__ws"]),
        "worst_hold_slack_ns": float(metrics["timing__hold__ws"]),
        "routing_drc_errors": int(metrics["route__drc_errors"]),
        "lvs_errors": int(metrics["design__lvs_error__count"]),
        "reported_electrical_limits": {name: int(metrics[f"design__max_{name}_violation__count"])
                                        for name in ("slew", "cap", "fanout")},
    }
    (REPORTS / "asic-metrics.csv").write_bytes(metrics_text.replace("\r\n", "\n").encode())
    (REPORTS / "asic.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
