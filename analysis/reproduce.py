#!/usr/bin/env python3
"""Reproduce governance indicators from the public South African financial AI survey.

Run:
    python reproduce.py "Artificial Intelligence in the South African Financial Sector_Final.xlsx"

Outputs in the results/ folder:
    summary.json         All scenarios, matches, diagnostics and metadata
    indicators.csv       All 14 indicator counts by scenario
    sector_summary.csv   Model-development/validation/monitoring counts by subsector
    matching_rows.csv    Equal-response row pairs (potential matches, NOT proven duplicates)

Requires Python 3.10+ and openpyxl: python -m pip install openpyxl
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from openpyxl import load_workbook

SECTORS = ("Banking", "Insurance", "Investments", "Lending", "Payments", "Pensions")
GOVERNANCE_COLUMN = 214  # Zero-based: Excel column IG (215th field)

# These labels MUST match the responses used by the source questionnaire.
INDICATORS = [
    ("Risk management", 68),
    ("Data governance", 55),
    ("Accountable person or persons with responsibility for AI/ML framework", 50),
    ("Ethical guidelines and/or principles", 49),
    ("AI/ML framework, principles, guidelines, or best practice", 45),
    ("Operational risk management", 45),
    ("Board oversight of AI/ML framework", 30),
    ("Model development, validation and ongoing monitoring", 28),
    ("Outsourcing and third party risk management", 28),
    ("Model risk management (Inc. ML model identification and classification)", 24),
    ("Explainability and/or interpretability requirements", 23),
    ("Delegated to a third party (e.g. outsourced or third party risk management)", 20),
    ("ML auditing (including through third parties)", 19),
    ("Implementation of international guidance or requirements (e.g. EU AI Act)", 18),
]


def cell_text(value):
    """Normalise stored cell values for *comparison*, not respondent identification."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return format(value, ".15g")
    return str(value).strip()


def selected_categories(value):
    """The source stores multiple governance categories separated by semicolons."""
    return {part.strip().casefold() for part in cell_text(value).split(";") if part.strip()}


def percent(count, total):
    return round(100 * count / total, 3)


def round_half_up_percent(count, total):
    """Nearest whole percentage, with .5 rounded upwards (not Python round())."""
    return (200 * count + total) // (2 * total)


def wilson_interval(count, total, z=1.96):
    """Descriptive binomial-model interval; NOT a representative survey CI."""
    p = count / total
    d = 1 + z*z/total
    center = (p + z*z/(2*total)) / d
    width = z * math.sqrt(p*(1-p)/total + z*z/(4*total*total)) / d
    return [round(100*(center-width), 2), round(100*(center+width), 2)]


def load_data(path):
    """Read every populated row and column from the original six sheets."""
    book = load_workbook(path, read_only=True, data_only=True)
    records = []
    sector_info = {}
    try:
        for sector in SECTORS:
            if sector not in book.sheetnames:
                raise ValueError(f"Missing expected worksheet: {sector}")
            sheet = book[sector]
            rows = sheet.iter_rows(values_only=True)
            header = next(rows, None)
            if not header:
                raise ValueError(f"{sector}: missing header row")
            used_columns = max(
                (i + 1 for i, value in enumerate(header) if cell_text(value)),
                default=0,
            )
            if used_columns <= GOVERNANCE_COLUMN:
                raise ValueError(f"{sector}: governance column missing")
            expected_question = "governance frameworks, controls and/or processes"
            if expected_question not in cell_text(header[GOVERNANCE_COLUMN]).casefold():
                raise ValueError(f"{sector}: column 215 is not the expected governance question")

            sector_records = []
            for excel_row, raw in enumerate(rows, start=2):
                if not any(cell_text(value) for value in raw):
                    continue
                values = tuple(
                    cell_text(raw[i]) if i < len(raw) else ""
                    for i in range(used_columns)
                )
                categories = selected_categories(raw[GOVERNANCE_COLUMN])
                if not categories:
                    raise ValueError(f"{sector} row {excel_row}: blank governance answer")
                sector_records.append({
                    "sector": sector, "row": excel_row,
                    "values": values, "categories": categories,
                })
            sector_info[sector] = {"rows": len(sector_records), "columns": used_columns}
            records.extend(sector_records)
    finally:
        book.close()
    return records, sector_info


def find_equal_rows(records, first_n_columns=None):
    """Within-sector equal *response content*, not proof of duplicate institutions."""
    seen = {}
    matches = []
    for record in records:
        vector = record["values"] if first_n_columns is None else record["values"][:first_n_columns]
        key = (record["sector"], vector)
        if key in seen:
            matches.append({"sector": record["sector"], "first_row": seen[key],
                            "matching_row": record["row"]})
        else:
            seen[key] = record["row"]
    return matches


def excluding_matches(records, matches):
    excluded = {(match["sector"], match["matching_row"]) for match in matches}
    return [record for record in records if (record["sector"], record["row"]) not in excluded]


def evaluate(records):
    total = len(records)
    table = []
    for label, published in INDICATORS:
        count = sum(label.casefold() in r["categories"] for r in records)
        rounded = round_half_up_percent(count, total)
        table.append({"indicator": label, "published_pct": published,
                      "count": count, "n": total, "pct": percent(count, total),
                      "rounded_pct": rounded, "matches_published": rounded == published})
    union = {INDICATORS[i][0].casefold() for i in (0, 5, 8, 9)}
    return {"n": total, "match_count": sum(row["matches_published"] for row in table),
            "risk_category_union_count": sum(bool(r["categories"] & union) for r in records),
            "indicators": table}


def write_csv(path, rows, columns):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path, help="Original publicly released survey workbook")
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    if not args.workbook.is_file():
        parser.error(f"Workbook not found: {args.workbook}")

    records, sector_info = load_data(args.workbook)
    full_matches = find_equal_rows(records)
    partial_matches = find_equal_rows(records, first_n_columns=215)
    scenarios = {
        "S0_original": records,
        "S1_full_match_sensitivity": excluding_matches(records, full_matches),
        "S2_215_field_sensitivity": excluding_matches(records, partial_matches),
    }
    results = {name: evaluate(data) for name, data in scenarios.items()}

    # Regression assertions: check against the archived public workbook, not
    # universal truths that would apply to updated datasets.
    assert len(records) == 228, "Unexpected source population: investigate workbook version"
    assert [result["n"] for result in results.values()] == [228, 220, 218]
    assert [result["match_count"] for result in results.values()] == [6, 12, 11]

    sector_rows = []
    model_label = INDICATORS[7][0].casefold()
    for sector in SECTORS:
        group = [record for record in records if record["sector"] == sector]
        count = sum(model_label in r["categories"] for r in group)
        sector_rows.append({"sector": sector, "count": count, "n": len(group),
                            "pct": percent(count, len(group)),
                            "wilson_reference_low_pct": wilson_interval(count, len(group))[0],
                            "wilson_reference_high_pct": wilson_interval(count, len(group))[1]})

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    report = {"source_filename": args.workbook.name,
              "source_sha256": hashlib.sha256(args.workbook.read_bytes()).hexdigest(),
              "notes": ["S1 and S2 are sensitivity scenarios, NOT established deduplication rules.",
                        "Governance responses are self-reported; they do not verify control effectiveness.",
                        "Published risk-management percentage remains unreconciled."],
              "sector_info": sector_info,
              "matching_rows": {"full": full_matches, "first_215_columns": partial_matches},
              "scenarios": results}
    (out / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    indicator_rows = [{"scenario": name, **row} for name, result in results.items()
                      for row in result["indicators"]]
    write_csv(out / "indicators.csv", indicator_rows,
              ["scenario", "indicator", "published_pct", "count", "n", "pct", "rounded_pct", "matches_published"])
    write_csv(out / "sector_summary.csv", sector_rows,
              ["sector", "count", "n", "pct", "wilson_reference_low_pct", "wilson_reference_high_pct"])
    write_csv(out / "matching_rows.csv",
              [{"comparison": name, **item} for name, items in (("full", full_matches), ("first_215_columns", partial_matches)) for item in items],
              ["comparison", "sector", "first_row", "matching_row"])

    print("Completed. Read the four files in:", out.resolve())
    for name, result in results.items():
        print(f"  {name}: N={result['n']}, matches={result['match_count']}/14")
    print("Matching row patterns:", len(full_matches), "full;", len(partial_matches), "first-215-field")


if __name__ == "__main__":
    main()
