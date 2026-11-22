"""Generate a Thai project report in narrative or formal academic style."""

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import cv2

from lemon_counter import process_lemon_image
from formal_report import build_formal_html
from narrative_report import build_narrative_html
from submission_report import build_submission_html
from repository_links import add_repository_links

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def compute_default_counts(config_data: Dict[str, Any], project_dir: Path) -> Dict[str, int]:
    """Run the single shared default parameter preset across all images for comparison."""
    default_params = dict(config_data["default"])
    default_params.pop("description", None)
    counts: Dict[str, int] = {}
    for img_name in config_data["images"]:
        img = cv2.imread(str(project_dir / img_name))
        res = process_lemon_image(img, default_params)
        counts[img_name] = res["count"]
    return counts


def build_html(config_data, metrics_list, default_counts, output_dir, style="submission"):
    """Render the selected report style with current settings and result checks."""
    renderer = {"narrative": build_narrative_html, "formal": build_formal_html,
                "submission": build_submission_html}[style]
    return add_repository_links(renderer(config_data, metrics_list, default_counts, output_dir))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate PDF term project report.")
    parser.add_argument("--config", type=Path, default=Path("configs.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    parser.add_argument("--pdf", type=Path, default=Path("Term_Project_Report.pdf"))
    parser.add_argument("--html-only", action="store_true", help="Only write output/report.html")
    parser.add_argument("--style", choices=("submission", "narrative", "formal"), default="submission")
    args = parser.parse_args()

    project_dir = args.config.parent.resolve()
    with open(args.config, "r", encoding="utf-8") as f:
        config_data = json.load(f)

    metrics_list: List[Dict[str, Any]] = []
    for img_name in config_data["images"]:
        stem = Path(img_name).stem
        metrics_path = args.output_dir / stem / "metrics.json"
        if not metrics_path.exists():
            raise FileNotFoundError(
                f"Missing {metrics_path}. Run `lemon_counter.py --all` first."
            )
        with open(metrics_path, "r", encoding="utf-8") as f:
            metrics_list.append(json.load(f))

    default_counts = compute_default_counts(config_data, project_dir)
    html_text = build_html(config_data, metrics_list, default_counts, args.output_dir, args.style)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    html_path = (args.output_dir / "report.html").resolve()
    html_path.write_text(html_text, encoding="utf-8")
    print(f"Wrote HTML report: {html_path}")

    if args.html_only:
        return

    pdf_path = args.pdf.resolve()
    cmd = [
        CHROME_PATH,
        "--headless=new",
        "--user-data-dir=/tmp/chrome_pdf_profile",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    subprocess.run(cmd, check=True)
    print(f"Generated PDF report: {pdf_path}")


if __name__ == "__main__":
    main()
