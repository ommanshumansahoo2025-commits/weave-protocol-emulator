"""Read the running autonomous demo through the Xen-10's FT2232 JTAG port."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess


PINS = {
    50: "reset_released", 52: "irq", 54: "run0", 56: "run1",
    57: "trace_full", 58: "fault", 59: "external_host", 60: "loader_done",
    75: "spi_sclk", 76: "spi_mosi", 78: "spi_cs_n", 79: "uart_tx",
}
STEADY = {
    "reset_released": 1, "run0": 1, "run1": 1, "trace_full": 0,
    "fault": 0, "external_host": 0, "loader_done": 1,
}


def summarize(log, samples):
    if not re.search(r"Part\(0\):\s+10M25SAE144\b", log):
        raise ValueError("JTAG did not identify the Xen-10 10M25SAE144")
    values = [(int(p), int(v)) for p, v in re.findall(r"^IO(\d+) = ([01])\s*$", log, re.M)]
    if [p for p, _ in values] != list(PINS) * samples:
        raise ValueError("Incomplete or out-of-order JTAG pin capture")
    counts = Counter(values)
    levels = {name: {"low": counts[pin, 0], "high": counts[pin, 1]} for pin, name in PINS.items()}
    faults = [name for name, value in STEADY.items() if levels[name]["high" if value else "low"] != samples]
    for name in ("spi_sclk", "spi_mosi", "spi_cs_n", "uart_tx"):
        if min(levels[name].values()) == 0:
            faults.append(name)
    return {
        "check": "autonomous startup and digital pin activity",
        "state": "pass" if not faults else "fail",
        "method": "JTAG SAMPLE/PRELOAD, one shift dr per simultaneous pad sample",
        "device": "10M25SAE144", "samples": samples, "levels": levels,
        "failed_checks": faults, "decoded_payload_or_measured_timing": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jtag", type=Path, help="board-supplied UrJTAG executable")
    parser.add_argument("--samples", type=int, default=512)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("sample count must be positive")
    executable = args.jtag.resolve()
    snapshot = ["shift dr", *(f"get signal IO{pin}" for pin in PINS)]
    commands = ["cable ft2232", "detect", "instruction SAMPLE/PRELOAD", "shift ir",
                *(snapshot * args.samples), "instruction BYPASS", "shift ir", "quit"]
    run = subprocess.run([str(executable)], cwd=executable.parent, input="\n".join(commands)+"\n",
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         errors="replace", timeout=120, check=True)
    result = summarize(run.stdout, args.samples)
    report = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    print(report, end="")
    return 0 if result["state"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
