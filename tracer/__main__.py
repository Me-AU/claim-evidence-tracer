"""Generate a static viewer and a machine-readable example offline."""
import argparse
import json
from pathlib import Path
from . import trace, verify

HOME = Path(__file__).resolve().parents[1]


def generate(records):
    if len(records) != 4:
        raise ValueError("The walkthrough uses four ordered example records")
    table = {}
    for bits in range(16):
        active = [r["id"] for i, r in enumerate(records) if bits & (1 << i)]
        for previous in (None, "supported"):
            result = trace(records, active, previous=previous)
            verify(records, active, result, previous=previous)
            table[str(bits) + ("-" if previous else "")] = result
    return {"records": records, "traces": table}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=Path, default=HOME / "example/records.json")
    parser.add_argument("--out", type=Path, default=Path("build"))
    args = parser.parse_args()
    records = json.loads(args.records.read_text(encoding="utf8"))
    data = generate(records)
    args.out.mkdir(parents=True, exist_ok=True)
    template = Path(__file__).with_name("viewer.html").read_text(encoding="utf8")
    payload = json.dumps(data, ensure_ascii=True).replace("<", r"\u003c")
    (args.out / "index.html").write_text(template.replace("__TRACE_DATA__", payload), encoding="utf8", newline="\n")
    sample = json.dumps(data["traces"]["15"], indent=2)
    (args.out / "trace.json").write_text(sample + "\n", encoding="utf8", newline="\n")
    print("Open", args.out / "index.html")
    print("Conflict example:", args.out / "trace.json")


if __name__ == "__main__":
    main()
