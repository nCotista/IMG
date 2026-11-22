"""Evaluate automatic inference against human reference corrections (offline only)."""

import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

from lemon_counter import process_lemon_image


def main():
    root = Path(__file__).resolve().parent
    config = json.loads((root / "configs.json").read_text())
    feedback = json.loads((root / "review_feedback.json").read_text())
    evaluations = []
    for reference in feedback["images"]:
        name = reference["image"]
        path = root / name
        baseline_path = root / "output" / reference.get("source_output_dir", "") / Path(name).stem / "metrics.json"
        baseline = json.loads(baseline_path.read_text())
        if hashlib.sha256(path.read_bytes()).hexdigest() != reference["image_sha256"]:
            raise ValueError("Reference image changed")
        if hashlib.sha256(baseline_path.read_bytes()).hexdigest() != reference["metrics_sha256"]:
            raise ValueError("Reference baseline changed")
        metrics_path = root / "output" / Path(name).stem / "metrics.json"
        metrics = json.loads(metrics_path.read_text())
        params = dict(config["default"])
        params.pop("description", None)
        params.update(config["images"][name]["params"])
        if metrics["params"] != params:
            raise ValueError("Rerun lemon_counter.py --all with the current settings first")
        image = cv2.imread(str(path))
        result = process_lemon_image(image, params)
        if result["detections"] != metrics["detections"]:
            raise ValueError("Saved automatic detections are stale")
        labels = result["instance_labels"]
        source = {d["id"]: d for d in baseline["detections"]}
        cases = []
        for correction in reference["corrections"]:
            sid, action = correction["source_id"], correction["action"]
            if action == "reject":
                points = [source[sid]["centroid"]]
                ids = [int(labels[y, x]) for x, y in points]
                passed = ids == [0]
                expectation = "Reviewed leaf must not be counted"
            else:
                points = correction["points"]
                if action == "add":
                    points = [source[sid]["centroid"]] + points
                ids = [int(labels[y, x]) for x, y in points]
                passed = all(i > 0 for i in ids) and len(set(ids)) == len(ids)
                expectation = "Reference fruit must have separate automatic instances"
            cases.append(dict(source_id=sid, action=action, points=points,
                              expected=expectation, automatic_ids=ids, passed=passed))
        stress = []
        for factor in (.9, 1.1):
            changed = process_lemon_image(np.clip(image*factor, 0, 255).astype(np.uint8), params)
            stress.append(dict(brightness_multiplier=factor, count=changed["count"]))
        evaluation = dict(image=name, image_sha256=reference["image_sha256"],
                          metrics_sha256=hashlib.sha256(metrics_path.read_bytes()).hexdigest(),
                          automatic_count=result["count"], cases=cases,
                          all_reference_cases_passed=all(c["passed"] for c in cases),
                          brightness_stress=stress,
                          scope="Development-image checks for four user-identified errors; not an independent accuracy estimate.")
        evaluations.append(evaluation)
        print(f"{name}: {sum(c['passed'] for c in cases)}/{len(cases)} reference cases passed; automatic count {result['count']}")
    (root / "output/automatic_validation.json").write_text(json.dumps(evaluations, indent=2)+"\n")
    if not all(e["all_reference_cases_passed"] for e in evaluations):
        raise SystemExit("An automatic reference check failed")


if __name__ == "__main__":
    main()
