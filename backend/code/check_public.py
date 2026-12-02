import argparse
import json
import sys

from fetch_openreview import OR_RAW, login, retry


def main():
    ap = argparse.ArgumentParser(description="Mark each cached rejected or withdrawn submission public only when OpenReview lists 'everyone' among its readers and it has a PDF.")
    ap.parse_args()
    v2, _ = login()
    seen = {}
    for path in sorted(OR_RAW.glob("*.json")):
        d = json.loads(path.read_text())
        changed = False
        for n in d.get("notes", []):
            if n["status"] not in ("rejected", "withdrawn"):
                continue
            f = n["forum"]
            if f not in seen:
                try:
                    note = retry(v2.get_note, f)
                    seen[f] = "everyone" in (note.readers or []) and bool((note.content.get("pdf") or {}).get("value"))
                except Exception as e:
                    print(f"  {f}: {e}", file=sys.stderr)
                    seen[f] = False
            if n.get("public") != seen[f]:
                n["public"] = seen[f]
                changed = True
        if changed:
            path.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    print(f"{sum(seen.values())} of {len(seen)} rejected or withdrawn submissions are public")
    for f, ok in sorted(seen.items(), key=lambda x: x[1]):
        print(f"  {'public ' if ok else 'private'} {f}")


if __name__ == "__main__":
    main()
