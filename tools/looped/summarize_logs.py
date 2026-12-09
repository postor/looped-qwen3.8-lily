#!/usr/bin/env python3
"""Summarize existing Lily logs without sending requests or exposing prompts."""
import argparse
import json
from pathlib import Path
import re
import statistics

REQUEST = re.compile(r": (\d+) prompt tokens \((\d+) cached[^)]*\), (\d+) generated, "
                     r"prefix ([\d.]+)s, decode ([\d.]+)s \(([\d.]+) tok/s\)")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    p.add_argument("--min-generated", type=int, default=128)
    args = p.parse_args()
    mode = None
    rows = []
    for line in args.log.read_text(errors="replace").splitlines():
        m = re.search(r"looped: T=(\d+),", line)
        if m:
            mode = int(m[1])
        if "looped: T=1," in line:
            mode = 1
        m = REQUEST.search(line)
        if not m or mode is None:
            continue
        prompt, cached, generated = map(int, m.group(1, 2, 3))
        seconds, rate = map(float, m.group(5, 6))
        if generated >= args.min_generated and seconds > 0:
            rows.append((mode, prompt, cached, generated, seconds, rate))
    result = {"method": "observational service logs; rounded durations; unpaired requests",
              "min_generated": args.min_generated, "groups": []}
    for mode in sorted({r[0] for r in rows}):
        for lower, upper, label in [(0, 4096, "<4K"), (4096, 16384, "4K-16K"),
                                    (16384, 65536, "16K-64K"), (65536, 10**12, "64K+")]:
            group = [r for r in rows if r[0] == mode and lower <= r[1] < upper]
            if group:
                result["groups"].append({"passes": mode, "context": label, "requests": len(group),
                    "median_tps": statistics.median(r[5] for r in group),
                    "weighted_tps_from_rounded_seconds": sum(r[3] for r in group) / sum(r[4] for r in group),
                    "generated_tokens": sum(r[3] for r in group),
                    "requests_with_cached_prompt": sum(r[2] > 0 for r in group)})
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
