# SPDX-License-Identifier: GPL-3.0-or-later
"""Command-line entry point for OpenDelta-VHR."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from opendelta_vhr.config import OpenDeltaConfig
from opendelta_vhr.stac import OpenSTACClient


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="opendelta-vhr",
        description="OpenDelta-VHR — Post-NICFI Sovereign VHR Change-First Engine (GPL-3.0-or-later).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    probe = sub.add_parser("probe-stac", help="Query live open STAC cascade for a WGS84 bounding box.")
    probe.add_argument("--bbox", nargs=4, type=float, required=True, metavar=("MINX", "MINY", "MAXX", "MAXY"))
    probe.add_argument("--cutoff-date", default="2019-07-31")
    probe.add_argument("--force-sar", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "probe-stac":
        cfg = OpenDeltaConfig(cutoff_date=args.cutoff_date)
        with OpenSTACClient(cfg) as client:
            res = client.select_cascade(tuple(args.bbox), force_sar_fallback=args.force_sar)
        out = {
            "cutoff_date": cfg.cutoff_date,
            "optical_status": res.optical_status,
            "sar_fallback_triggered": res.sar_fallback_triggered,
            "rejected_non_l4_count": res.rejected_non_l4_count,
            "s2_anchor": res.s2_anchor.to_metadata_dict() if res.s2_anchor else None,
            "s2_recent": res.s2_recent.to_metadata_dict() if res.s2_recent else None,
            "cbers4a_l4_dn": res.cbers4a_l4_dn.to_metadata_dict() if res.cbers4a_l4_dn else None,
            "cbers4a_l4_fused": res.cbers4a_l4_fused.to_metadata_dict() if res.cbers4a_l4_fused else None,
            "sentinel1_sar": res.sentinel1_sar.to_metadata_dict() if res.sentinel1_sar else None,
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
