"""Build an explicit allowlist ZIP containing the report and runnable project source."""

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from bs4 import BeautifulSoup


def main():
    root = Path(__file__).resolve().parent
    soup = BeautifulSoup((root / "output/report.html").read_text(), "html.parser")
    if "submission" not in soup.body.get("class", []):
        raise ValueError("Generate the submission report before packaging")
    for name in ("lemon_counter.py", "configs.json"):
        nodes = soup.find_all("pre", attrs={"data-source-file": name})
        nodes.sort(key=lambda node: int(node["data-start"]))
        if ''.join(node.get_text() for node in nodes) != (root / name).read_text():
            raise ValueError(f"Report source appendix is stale or incomplete: {name}")
    pdf = root / "Term_Project_Report.pdf"
    if not pdf.read_bytes().startswith(b"%PDF"):
        raise ValueError("The PDF is missing or invalid")

    source_files = ["lemon_counter.py", "configs.json", "report_members.json", "requirements.txt",
                    "requirements-report.txt", "README_TH.md", "ASSIGNMENT_CHECKLIST.md", "EVALUATION.md",
                    "generate_report.py", "formal_report.py", "narrative_report.py", "submission_report.py",
                    "repository_links.py", "repository.json", "README.md",
                    "export_word.py", "build_submission.py", "validate_reference.py", "test_lemon_counter.py",
                    "review_detections.py", "apply_review.py", "review_feedback.json",
                    "digital-image-processing-skill/scripts/dip_toolkit.py",
                    "digital-image-processing-skill/references/formulas_and_theory.md",
                    "Term_Project_Report.pdf", "Term_Project_Report.docx"]
    files = {name: root / name for name in source_files}
    files["assignment/Term_Project.pdf"] = root / "Term_Project_6a924bc68090d.pdf"
    config = json.loads((root / "configs.json").read_text())
    for name in config["images"]:
        files[name] = root / name
        folder = root / "output" / Path(name).stem
        for file in folder.iterdir():
            if file.suffix in (".jpg", ".json"):
                files[str(file.relative_to(root))] = file
    for name in ("results.csv", "parameters.csv", "summary.json", "automatic_validation.json"):
        files["output/" + name] = root / "output" / name
    for file in (root / "output/report_trials").iterdir():
        if file.suffix in (".jpg", ".json"):
            files[str(file.relative_to(root))] = file
    baseline = root / "output/before_automatic_refinement"
    for relative in ("lemon_counter.py", "configs.json", "lemon_tree2_6a924be2db8e0/metrics.json",
                     "lemon_tree2_6a924be2db8e0/09_final_counted.jpg"):
        path = baseline / relative
        files[str(path.relative_to(root))] = path

    manifest = ''.join(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}\n"
                       for name, path in sorted(files.items()))
    target = root / "Lemon_Term_Project_Submission.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, "Lemon_Term_Project/" + name)
        archive.writestr("Lemon_Term_Project/SHA256SUMS.txt", manifest)
    print(f"Created {target} ({len(files)+1} entries; {target.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
