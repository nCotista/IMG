"""Build candidate review sheets and a parameter sensitivity audit.

Run after lemon_counter.py --all. Does not change detector settings or assign truth.
"""

import argparse
import csv
import hashlib
import html
import json
from pathlib import Path

import cv2

from lemon_counter import process_lemon_image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    review = args.output_dir / "review"
    review.mkdir(parents=True, exist_ok=True)
    sections, sensitivity, annotations = [], [], []
    for name, entry in config["images"].items():
        image_path = args.config.parent / name
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"Cannot read {image_path}")
        metrics = json.loads((args.output_dir / Path(name).stem / "metrics.json").read_text())
        params = dict(config["default"])
        params.pop("description", None)
        params.update(entry.get("params", {}))
        if params != metrics["params"]:
            raise ValueError("Settings changed: rerun lemon_counter.py --all first")
        fingerprint = hashlib.sha256(image_path.read_bytes()).hexdigest()
        params_hash = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()
        cards = []
        height, width = image.shape[:2]
        for det in metrics["detections"]:
            x, y, w, h = det["bbox"]
            margin = max(12, round(max(w, h) * 0.35))
            left, top = max(0, x-margin), max(0, y-margin)
            crop = image[top:min(height, y+h+margin), left:min(width, x+w+margin)].copy()
            cv2.rectangle(crop, (x-left, y-top), (x+w-left-1, y+h-top-1), (255, 0, 255), 1)
            filename = f"{Path(name).stem}_{det['id']:03d}.jpg"
            cv2.imwrite(str(review / filename), crop)
            cards.append(f'<figure><img src="{filename}" alt="Candidate {det["id"]}">'
                         f'<figcaption>#{det["id"]} · {html.escape(det["kind"])}<br>'
                         f'x={x}, y={y}, w={w}, h={h}</figcaption></figure>')
            annotations.append(dict(image=name, image_sha256=fingerprint, params_sha256=params_hash,
                                    candidate_id=det["id"], x=x, y=y, width=w, height=h,
                                    status="unreviewed", linked_candidate_id="", notes=""))

        # Change one parameter at a time, keeping the current settings as the center.
        rows = [dict(image=name, variant="current", count=metrics["count"], delta=0,
                     parameter="", value="")]
        for key in ("min_peak_dist", "min_area", "rg_ratio"):
            for factor in (0.9, 1.1):
                altered = dict(params)
                value = params[key] * factor
                altered[key] = max(1, round(value)) if key != "rg_ratio" else round(value, 4)
                count = process_lemon_image(image, altered)["count"]
                rows.append(dict(image=name, variant=f"{key} x {factor}", count=count,
                                 delta=count-metrics["count"], parameter=key, value=altered[key]))
        sensitivity.extend(rows)
        lo, hi = min(r["count"] for r in rows), max(r["count"] for r in rows)
        overlay = f"{Path(name).stem}_reviewed.jpg"
        reviewed_link = (
            f'<p><a href="../reviewed/{overlay}">Human reference used for tuning (earlier run)</a> · '
            '<a href="../reviewed/summary.json">Correction evidence</a>. '
            'Crops below show the current automatic candidate IDs; reference IDs belong to the earlier run.</p>'
            if (args.output_dir / "reviewed" / overlay).exists() else ""
        )
        sections.append(f'<section><h2>{html.escape(name)}</h2>'
                        + reviewed_link +
                        f'<p>Current candidates: {metrics["count"]}. Counts under selected ±10% '
                        f'parameter changes: {lo}–{hi}. This is sensitivity, not a confidence interval '
                        f'or a bound on the true count.</p>'
                        f'<p><a href="../{Path(name).stem}/01_original.jpg">Original: inspect for missed fruit</a>'
                        f' · <a href="../{Path(name).stem}/09_final_counted.jpg">Numbered detections</a></p>'
                        '<div class="grid">'+''.join(cards)+'</div></section>')
        print(f"{name}: current={metrics['count']}, sensitivity={lo}–{hi}", flush=True)

    # Never overwrite an existing human review when rerunning this generator.
    annotation_path = review / "annotations_template.csv"
    if not annotation_path.exists():
        with annotation_path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(annotations[0]))
            writer.writeheader()
            writer.writerows(annotations)
    with (review / "sensitivity.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(sensitivity[0]))
        writer.writeheader()
        writer.writerows(sensitivity)
    (review / "index.html").write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<title>Lemon candidate review</title><style>
body{font:16px system-ui;margin:24px;color:#17252a} .grid{display:grid;
grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:12px}
figure{margin:0;padding:10px;border:1px solid #ccc}figure img{width:100%;height:150px;
object-fit:contain}section{margin-top:40px}figcaption{font-size:14px}</style>
<h1>Review visible lemon candidates</h1>
<p>True counts are unknown. Boxes show candidate regions; neighboring fruit may also appear in a crop.
Review the original independently first to reduce anchoring on the detector output. Mark visible
fruit as definite or uncertain, including fruit with no detection. Fully hidden fruit are outside scope.</p>
<p>Copy annotations_template.csv before editing. Use statuses definite_fruit, uncertain, nonfruit,
duplicate, or merged_fruits; record related IDs in linked_candidate_id. Add missed-fruit rows with
blank candidate_id and image coordinates. Do not count duplicate or merged detections as individual
confirmed fruit without resolving them. Annotations are manual evidence, not automatic ground truth.
The template is preserved on reruns; compare its image and parameter hashes before reusing it.</p>
<p><a href="annotations_template.csv">Review CSV template</a> ·
<a href="sensitivity.csv">Parameter sensitivity results</a></p>
''' + ''.join(sections) + '</html>')


if __name__ == "__main__":
    main()
