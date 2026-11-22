"""Apply explicit human review to saved detections without altering the detector.

Usage: ./venv/bin/python apply_review.py
Outputs are separate from the automatic pipeline. Original candidate IDs remain
in metadata; displayed fruit numbers run consecutively from 1 to the reviewed total.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import cv2


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply_corrections(metrics, feedback):
    """Return reviewed candidates, rejecting ambiguous or stale edit instructions."""
    source = {d["id"]: d for d in metrics["detections"]}
    edits = {}
    for edit in feedback["corrections"]:
        sid = edit["source_id"]
        if sid not in source or sid in edits:
            raise ValueError(f"Unknown or repeated source candidate: {sid}")
        if edit["action"] not in ("reject", "split", "add"):
            raise ValueError("Review actions must be reject, split or add")
        if edit["action"] in ("split", "add"):
            points = edit["points"]
            minimum = 2 if edit["action"] == "split" else 1
            if len(points) < minimum or len({tuple(p) for p in points}) != len(points):
                raise ValueError("Review points must be distinct; a split requires at least two")
            height = metrics["inspection"]["rows_M"]
            width = metrics["inspection"]["cols_N"]
            if any(not (0 <= px < width and 0 <= py < height) for px, py in points):
                raise ValueError("Review points must lie within the image")
            x, y, w, h = source[sid]["bbox"]
            if edit["action"] == "split" and any(not (x <= px < x+w and y <= py < y+h) for px, py in points):
                raise ValueError(f"Split points must lie within source region {sid}")
        edits[sid] = edit
    reviewed = []
    for sid, detection in source.items():
        edit = edits.get(sid)
        if edit and edit["action"] == "reject":
            continue
        if edit and edit["action"] == "split":
            for point in edit["points"]:
                reviewed.append(dict(source_id=sid, centroid=point,
                                     origin="human_split", review_status="user_identified_fruit"))
        else:
            reviewed.append(dict(source_id=sid, centroid=detection["centroid"],
                                 bbox=detection["bbox"], origin="automatic",
                                 review_status="not_individually_verified"))
        if edit and edit["action"] == "add":
            for point in edit["points"]:
                reviewed.append(dict(source_id=sid, centroid=point, origin="human_added",
                                     review_status="user_identified_fruit"))
    reviewed.sort(key=lambda d: (d["centroid"][1], d["centroid"][0]))
    for number, detection in enumerate(reviewed, 1):
        detection["id"] = number
        detection["label"] = str(number)
    return reviewed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feedback", type=Path, default=Path("review_feedback.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()
    data = json.loads(args.feedback.read_text())
    folder = args.output_dir / "reviewed"
    folder.mkdir(parents=True, exist_ok=True)
    summaries = []
    for feedback in data["images"]:
        name = feedback["image"]
        image_path = args.feedback.parent / name
        metrics_path = args.output_dir / feedback.get("source_output_dir", "") / Path(name).stem / "metrics.json"
        if sha256(image_path) != feedback["image_sha256"] or sha256(metrics_path) != feedback["metrics_sha256"]:
            raise ValueError("Image or automatic results changed. Recheck review anchors before applying feedback.")
        metrics = json.loads(metrics_path.read_text())
        reviewed = apply_corrections(metrics, feedback)
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"Cannot read {image_path}")
        # Enlarge for legible labels. Points indicate reviewed fruit identities,
        # not estimated segmentation boundaries for the occluded fruit.
        scale = 3
        canvas = cv2.resize(image, None, fx=scale, fy=scale)

        def label(text, point, color):
            px, py = (int(v * scale) for v in point)
            pos = (max(3, px-14), max(19, py-12))
            cv2.putText(canvas, text, pos, cv2.FONT_HERSHEY_SIMPLEX, .58, (0, 0, 0), 4, cv2.LINE_AA)
            cv2.putText(canvas, text, pos, cv2.FONT_HERSHEY_SIMPLEX, .58, color, 1, cv2.LINE_AA)

        for d in reviewed:
            point = tuple(int(v*scale) for v in d["centroid"])
            human = d["origin"].startswith("human_")
            color = (255, 0, 255) if human else (0, 255, 0)
            if "bbox" in d:
                x, y, w, h = d["bbox"]
                cv2.rectangle(canvas, (x*scale,y*scale), ((x+w)*scale,(y+h)*scale), color, 1)
            cv2.circle(canvas, point, 9 if human else 4, color, 2, cv2.LINE_AA)
            label(d["label"], d["centroid"], color)
        source = {d["id"]: d for d in metrics["detections"]}
        for edit in feedback["corrections"]:
            if edit["action"] == "reject":
                center = source[edit["source_id"]]["centroid"]
                cv2.drawMarker(canvas, tuple(v*scale for v in center), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 24, 2)
                label("LEAF", center, (0, 0, 255))
        badge = f"Reviewed: {len(reviewed)} (manual corrections)"
        cv2.putText(canvas, badge, (12, canvas.shape[0]-14), cv2.FONT_HERSHEY_SIMPLEX, .7, (0,0,0), 5, cv2.LINE_AA)
        cv2.putText(canvas, badge, (12, canvas.shape[0]-14), cv2.FONT_HERSHEY_SIMPLEX, .7, (255,255,255), 1, cv2.LINE_AA)
        overlay_name = f"{Path(name).stem}_reviewed.jpg"
        cv2.imwrite(str(folder / overlay_name), canvas)
        summaries.append(dict(image=name, image_sha256=feedback["image_sha256"],
                              source_metrics=str(metrics_path.relative_to(args.output_dir)),
                              metrics_sha256=feedback["metrics_sha256"],
                              automatic_count=metrics["count"], reviewed_count=len(reviewed),
                              user_reported_count=feedback.get("user_reported_count"),
                              scope="Four user-supplied object corrections; other candidates remain unverified.",
                              corrections=feedback["corrections"], detections=reviewed,
                              overlay=overlay_name))
        print(f"{name}: automatic={metrics['count']}, reviewed={len(reviewed)}")
    (folder / "summary.json").write_text(json.dumps(summaries, indent=2)+"\n")
    with (folder / "results.csv").open("w", newline="") as f:
        fields = ["image", "automatic_count", "reviewed_count", "user_reported_count", "scope"]
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(summaries)


if __name__ == "__main__":
    main()
