"""Built-in Data Analysis engine tools: profile, analyze, clean/Excel export, and live SVG dashboard.

Supports CSV, TSV, JSON, and real Excel (.xlsx via openpyxl) datasets offline with
strict workspace confinement for all output files.
"""

from __future__ import annotations

import asyncio
import csv
import html
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

from engine.computer import AgentComputer
from engine.tools.registry import ToolRegistry, ToolSpec


def _parse_float(raw: str) -> float | None:
    s = str(raw or "").strip()
    if not s:
        return None
    cleaned = s.replace(",", "").replace("$", "").replace("€", "").replace("£", "").replace("%", "").strip()
    try:
        val = float(cleaned)
        if val != val:  # NaN check
            return None
        return val
    except ValueError:
        return None


def _resolve_dataset_path(raw_path: str, workspace_dir: Path, repo_root: Path) -> Path | None:
    raw = str(raw_path or "").strip()
    if not raw:
        return None
    candidate = Path(raw).expanduser()
    if candidate.is_absolute():
        return candidate.resolve() if candidate.is_file() else None
    roots = [
        workspace_dir,
        repo_root / ".agent_computer" / "uploads",
        repo_root / ".agent_computer" / "workspace",
        repo_root,
    ]
    for root in roots:
        p = (root / candidate).resolve()
        if p.is_file():
            return p
    return None


def _safe_output_path(raw_out: str, workspace_dir: Path, default_name: str) -> Path:
    root = workspace_dir.resolve()
    name = str(raw_out or "").strip() or default_name
    p = Path(name)
    target = (p if p.is_absolute() else (root / p)).resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"Output path must stay inside the active workspace: {root}")
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def load_dataset(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Load CSV, TSV, JSON, or XLSX into normalized (headers, rows_of_strings)."""
    suffix = path.suffix.lower()
    if suffix in (".csv", ".tsv"):
        delim = "\t" if suffix == ".tsv" else ","
        with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as fh:
            reader = csv.DictReader(fh, delimiter=delim)
            headers = [str(h or "").strip() for h in (reader.fieldnames or [])]
            rows: list[dict[str, str]] = []
            for raw_row in reader:
                row = {h: str(raw_row.get(h) if raw_row.get(h) is not None else "") for h in headers}
                rows.append(row)
        return headers, rows

    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        items: list[Any] = []
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            for key in ("results", "data", "rows", "contacts", "items"):
                if isinstance(data.get(key), list):
                    items = data[key]
                    break
            if not items:
                items = [data]
        headers: list[str] = []
        rows = []
        for item in items:
            if not isinstance(item, dict):
                continue
            for k in item.keys():
                ks = str(k)
                if ks not in headers:
                    headers.append(ks)
            rows.append({str(k): "" if v is None else str(v) for k, v in item.items()})
        for r in rows:
            for h in headers:
                r.setdefault(h, "")
        return headers, rows

    if suffix == ".xlsx":
        import openpyxl

        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            ws = wb.active
            if ws is None:
                return [], []
            it = ws.iter_rows(values_only=True)
            header_raw = next(it, None)
            if not header_raw:
                return [], []
            headers = [str(c).strip() if c is not None else f"col_{i+1}" for i, c in enumerate(header_raw)]
            rows = []
            for tup in it:
                row = {
                    headers[i]: ("" if i >= len(tup) or tup[i] is None else str(tup[i]))
                    for i in range(len(headers))
                }
                rows.append(row)
            return headers, rows
        finally:
            wb.close()

    raise ValueError(f"Unsupported dataset format '{suffix}'. Use .csv, .tsv, .json, or .xlsx.")


def profile_dataset(headers: list[str], rows: list[dict[str, str]], sample_rows: int = 5) -> dict[str, Any]:
    row_count = len(rows)
    col_count = len(headers)
    seen_tuples: set[tuple[str, ...]] = set()
    dup_count = 0
    for r in rows:
        key = tuple(str(r.get(h, "")).strip() for h in headers)
        if key in seen_tuples:
            dup_count += 1
        else:
            seen_tuples.add(key)

    total_cells = row_count * col_count
    total_missing = 0
    columns_info: list[dict[str, Any]] = []

    for h in headers:
        vals = [str(r.get(h, "")).strip() for r in rows]
        non_empty = [v for v in vals if v != ""]
        missing = row_count - len(non_empty)
        total_missing += missing
        nums = [p for p in (_parse_float(v) for v in non_empty) if p is not None]
        is_numeric = bool(non_empty) and (len(nums) / len(non_empty)) >= 0.8

        info: dict[str, Any] = {
            "name": h,
            "type": "numeric" if is_numeric else "categorical",
            "non_null": len(non_empty),
            "missing": missing,
            "missing_pct": round((missing / row_count) * 100.0, 1) if row_count else 0.0,
            "unique_count": len(set(non_empty)),
        }
        if is_numeric and nums:
            info["stats"] = {
                "min": round(min(nums), 4),
                "max": round(max(nums), 4),
                "sum": round(sum(nums), 4),
                "mean": round(statistics.mean(nums), 4),
                "median": round(statistics.median(nums), 4),
            }
        else:
            counts = Counter(non_empty).most_common(5)
            info["top_values"] = [{"value": val, "count": cnt} for val, cnt in counts]
        columns_info.append(info)

    return {
        "row_count": row_count,
        "column_count": col_count,
        "duplicate_rows": dup_count,
        "total_missing_cells": total_missing,
        "missing_pct": round((total_missing / total_cells) * 100.0, 1) if total_cells else 0.0,
        "columns": columns_info,
        "sample": rows[: max(0, min(int(sample_rows), 20))],
    }


def analyze_dataset(
    headers: list[str],
    rows: list[dict[str, str]],
    group_by: str = "",
    value_column: str = "",
    agg: str = "count",
    filter_column: str = "",
    filter_contains: str = "",
    sort_desc: bool = True,
    limit: int = 25,
) -> dict[str, Any]:
    filtered = list(rows)
    fcol = str(filter_column or "").strip()
    fval = str(filter_contains or "").strip().lower()
    if fcol and fval:
        filtered = [r for r in filtered if fval in str(r.get(fcol, "")).lower()]

    total_filtered = len(filtered)
    gcol = str(group_by or "").strip()
    vcol = str(value_column or "").strip()
    agg_key = str(agg or "count").strip().lower()
    cap = max(1, min(int(limit or 25), 200))

    if gcol:
        if gcol not in headers:
            return {"ok": False, "error": f"Column '{gcol}' not found. Available: {headers}"}
        if vcol and vcol not in headers:
            return {"ok": False, "error": f"Value column '{vcol}' not found. Available: {headers}"}

        buckets: dict[str, list[dict[str, str]]] = defaultdict(list)
        for r in filtered:
            label = str(r.get(gcol, "")).strip() or "(blank)"
            buckets[label].append(r)

        groups: list[dict[str, Any]] = []
        for label, g_rows in buckets.items():
            cnt = len(g_rows)
            entry: dict[str, Any] = {
                "group": label,
                "count": cnt,
                "pct": round((cnt / total_filtered) * 100.0, 1) if total_filtered else 0.0,
            }
            if vcol:
                nums = [p for p in (_parse_float(r.get(vcol, "")) for r in g_rows) if p is not None]
                if nums:
                    entry["sum"] = round(sum(nums), 4)
                    entry["mean"] = round(statistics.mean(nums), 4)
                    entry["min"] = round(min(nums), 4)
                    entry["max"] = round(max(nums), 4)
                    entry["median"] = round(statistics.median(nums), 4)
                else:
                    entry["sum"] = 0.0
                    entry["mean"] = 0.0
                    entry["min"] = 0.0
                    entry["max"] = 0.0
                    entry["median"] = 0.0
            groups.append(entry)

        sort_field = agg_key if (agg_key == "count" or (vcol and agg_key in ("sum", "mean", "min", "max", "median"))) else "count"
        groups.sort(key=lambda g: g.get(sort_field, 0), reverse=bool(sort_desc))
        return {
            "ok": True,
            "filtered_rows": total_filtered,
            "group_by": gcol,
            "value_column": vcol,
            "agg": sort_field,
            "group_count": len(groups),
            "groups": groups[:cap],
        }

    result: dict[str, Any] = {
        "ok": True,
        "filtered_rows": total_filtered,
        "rows": filtered[:cap],
    }
    if vcol:
        if vcol not in headers:
            return {"ok": False, "error": f"Value column '{vcol}' not found. Available: {headers}"}
        nums = [p for p in (_parse_float(r.get(vcol, "")) for r in filtered) if p is not None]
        if nums:
            result["value_summary"] = {
                "column": vcol,
                "count": len(nums),
                "sum": round(sum(nums), 4),
                "mean": round(statistics.mean(nums), 4),
                "median": round(statistics.median(nums), 4),
                "min": round(min(nums), 4),
                "max": round(max(nums), 4),
            }
    return result


def clean_and_export_dataset(
    headers: list[str],
    rows: list[dict[str, str]],
    out_path: Path,
    deduplicate: bool = True,
    trim_whitespace: bool = True,
    drop_empty_rows: bool = True,
) -> dict[str, Any]:
    rows_before = len(rows)
    empty_removed = 0
    dups_removed = 0
    seen: set[tuple[str, ...]] = set()
    cleaned: list[dict[str, str]] = []

    for r in rows:
        nr = {
            h: (str(r.get(h, "")).strip() if trim_whitespace else str(r.get(h, "")))
            for h in headers
        }
        if drop_empty_rows and not any(v.strip() for v in nr.values()):
            empty_removed += 1
            continue
        if deduplicate:
            key = tuple(v.lower() for v in (nr[h].strip() for h in headers))
            if key in seen:
                dups_removed += 1
                continue
            seen.add(key)
        cleaned.append(nr)

    if out_path.suffix.lower() == ".xlsx":
        import openpyxl
        from openpyxl.styles import Font, PatternFill

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Data"
        ws.append(headers)
        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_font = Font(bold=True, color="F8FAFC")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
        for nr in cleaned:
            ws.append([nr[h] for h in headers])
        for col_idx, h in enumerate(headers, 1):
            max_len = max([len(str(h))] + [len(str(nr[h])) for nr in cleaned[:200]])
            ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = min(max_len + 3, 48)
        wb.save(out_path)
        wb.close()
    else:
        with out_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=headers)
            writer.writeheader()
            writer.writerows(cleaned)

    return {
        "ok": True,
        "output_path": str(out_path),
        "format": out_path.suffix.lower().lstrip(".") or "csv",
        "rows_before": rows_before,
        "rows_after": len(cleaned),
        "empty_rows_removed": empty_removed,
        "duplicates_removed": dups_removed,
    }


def build_dashboard_html(
    title: str,
    source_name: str,
    headers: list[str],
    rows: list[dict[str, str]],
    group_by: str = "",
    value_column: str = "",
) -> str:
    prof = profile_dataset(headers, rows, sample_rows=0)
    completeness = round(100.0 - float(prof["missing_pct"]), 1)

    chosen_group = str(group_by or "").strip()
    if not chosen_group or chosen_group not in headers:
        cat_candidates = [
            c for c in prof["columns"]
            if c["type"] == "categorical" and 2 <= c["unique_count"] <= 40
        ]
        if cat_candidates:
            chosen_group = str(cat_candidates[0]["name"])
        elif headers:
            chosen_group = headers[0]

    chosen_val = str(value_column or "").strip()
    if not chosen_val or chosen_val not in headers:
        num_candidates = [c for c in prof["columns"] if c["type"] == "numeric"]
        chosen_val = str(num_candidates[0]["name"]) if num_candidates else ""

    agg_mode = "sum" if chosen_val else "count"
    chart_svg = "<div class='muted'>No categorical column available for chart.</div>"
    chart_subtitle = ""
    if chosen_group:
        analysis = analyze_dataset(
            headers, rows, group_by=chosen_group, value_column=chosen_val, agg=agg_mode, limit=12
        )
        groups = analysis.get("groups") or []
        metric_key = "sum" if (chosen_val and groups and "sum" in groups[0]) else "count"
        chart_subtitle = f"Top {len(groups)} by {chosen_group} ({'Sum of ' + chosen_val if metric_key == 'sum' else 'Row Count'})"
        if groups:
            max_val = max(float(g.get(metric_key) or 0) for g in groups) or 1.0
            row_h = 30
            svg_h = max(60, len(groups) * row_h + 16)
            bar_x = 185
            bar_max_w = 390
            svg_parts = [f'<svg viewBox="0 0 720 {svg_h}" width="100%" role="img" aria-label="{html.escape(chart_subtitle)}">']
            for idx, g in enumerate(groups):
                y = 10 + idx * row_h
                lbl = str(g["group"])
                if len(lbl) > 24:
                    lbl = lbl[:23] + "…"
                val = float(g.get(metric_key) or 0)
                bw = max(3, int(round((val / max_val) * bar_max_w)))
                val_txt = f"{val:,.2f}" if metric_key == "sum" else f"{int(val)} ({g['pct']}%)"
                svg_parts.append(
                    f'<text x="{bar_x - 10}" y="{y + 15}" text-anchor="end" fill="#cbd5e1" font-size="12">{html.escape(lbl)}</text>'
                    f'<rect x="{bar_x}" y="{y + 3}" width="{bar_max_w}" height="16" rx="4" fill="#17213a"/>'
                    f'<rect x="{bar_x}" y="{y + 3}" width="{bw}" height="16" rx="4" fill="url(#barGrad)"/>'
                    f'<text x="{bar_x + bar_max_w + 10}" y="{y + 15}" fill="#93c5fd" font-size="12" font-weight="600">{html.escape(val_txt)}</text>'
                )
            svg_parts.insert(
                1,
                '<defs><linearGradient id="barGrad" x1="0" y1="0" x2="1" y2="0">'
                '<stop offset="0%" stop-color="#5b8cff"/><stop offset="100%" stop-color="#7c5cff"/>'
                '</linearGradient></defs>',
            )
            svg_parts.append("</svg>")
            chart_svg = "".join(svg_parts)

    num_kpi_html = ""
    if chosen_val:
        col_meta = next((c for c in prof["columns"] if c["name"] == chosen_val), None)
        if col_meta and col_meta.get("stats"):
            st = col_meta["stats"]
            num_kpi_html = (
                f'<div class="kpi"><div class="kpi-label">Sum ({html.escape(chosen_val)})</div>'
                f'<div class="kpi-val">{st["sum"]:,.2f}</div>'
                f'<div class="kpi-sub">Avg: {st["mean"]:,.2f} · Med: {st["median"]:,.2f}</div></div>'
            )

    quality_rows = []
    for c in prof["columns"]:
        comp = round(100.0 - float(c["missing_pct"]), 1)
        quality_rows.append(
            f'<div class="q-row">'
            f'<span class="q-name">{html.escape(str(c["name"]))}</span>'
            f'<span class="q-type">{html.escape(str(c["type"]))}</span>'
            f'<div class="q-bar"><div class="q-fill" style="width:{comp}%"></div></div>'
            f'<span class="q-pct">{comp}%</span>'
            f'</div>'
        )

    thead = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    tbody = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(r.get(h, '')))}</td>" for h in headers) + "</tr>"
        for r in rows[:100]
    )

    safe_title = html.escape(title.strip() or f"Data Dashboard — {source_name}")
    safe_source = html.escape(source_name)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{safe_title}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 22px; background: #070b14; color: #e2e8f0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }}
  h1 {{ margin: 0 0 4px; font-size: 22px; color: #f8fafc; }}
  h2 {{ margin: 0 0 10px; font-size: 13px; text-transform: uppercase; letter-spacing: 0.07em; color: #94a3b8; }}
  .sub {{ font-size: 12.5px; color: #94a3b8; margin-bottom: 18px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin-bottom: 18px; }}
  .kpi {{ background: #0f1629; border: 1px solid rgba(148,163,184,0.18); border-radius: 12px; padding: 14px 16px; }}
  .kpi-label {{ font-size: 11px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.06em; }}
  .kpi-val {{ font-size: 24px; font-weight: 700; color: #f8fafc; margin-top: 4px; }}
  .kpi-sub {{ font-size: 11.5px; color: #93c5fd; margin-top: 4px; }}
  .grid {{ display: grid; grid-template-columns: 1.4fr 1fr; gap: 14px; margin-bottom: 18px; }}
  @media (max-width: 860px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  .card {{ background: #0f1629; border: 1px solid rgba(148,163,184,0.18); border-radius: 12px; padding: 16px; overflow: hidden; }}
  .muted {{ color: #94a3b8; font-size: 12.5px; }}
  .q-row {{ display: grid; grid-template-columns: 1.3fr 0.7fr 1.2fr 0.45fr; gap: 8px; align-items: center; margin-bottom: 8px; font-size: 12px; }}
  .q-name {{ overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #f1f5f9; }}
  .q-type {{ color: #93c5fd; font-size: 11px; }}
  .q-bar {{ background: #17213a; height: 8px; border-radius: 999px; overflow: hidden; }}
  .q-fill {{ background: linear-gradient(90deg, #22c55e, #5b8cff); height: 100%; border-radius: 999px; }}
  .q-pct {{ text-align: right; color: #cbd5e1; font-variant-numeric: tabular-nums; }}
  .table-wrap {{ overflow: auto; max-height: 360px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ border: 1px solid rgba(148,163,184,0.16); padding: 7px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #17213a; color: #93c5fd; position: sticky; top: 0; }}
  tr:nth-child(even) td {{ background: #0b1222; }}
</style>
</head>
<body>
  <h1>{safe_title}</h1>
  <div class="sub">Source: {safe_source} &middot; {prof["row_count"]} rows &middot; {prof["column_count"]} columns &middot; 100% offline SVG dashboard</div>
  <div class="kpis">
    <div class="kpi"><div class="kpi-label">Total Rows</div><div class="kpi-val">{prof["row_count"]:,}</div></div>
    <div class="kpi"><div class="kpi-label">Columns</div><div class="kpi-val">{prof["column_count"]}</div></div>
    <div class="kpi"><div class="kpi-label">Duplicates</div><div class="kpi-val">{prof["duplicate_rows"]}</div></div>
    <div class="kpi"><div class="kpi-label">Completeness</div><div class="kpi-val">{completeness}%</div><div class="kpi-sub">{prof["total_missing_cells"]} empty cell(s)</div></div>
    {num_kpi_html}
  </div>
  <div class="grid">
    <div class="card">
      <h2>{html.escape(chart_subtitle or "Breakdown Chart")}</h2>
      {chart_svg}
    </div>
    <div class="card">
      <h2>Column Quality</h2>
      {"".join(quality_rows)}
    </div>
  </div>
  <div class="card">
    <h2>Data Preview (First {min(len(rows), 100)} of {len(rows)} Rows)</h2>
    <div class="table-wrap">
      <table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>
    </div>
  </div>
</body>
</html>"""


def register_data_tools(
    registry: ToolRegistry,
    computer: AgentComputer | None = None,
    workspace_getter: Callable[[], Path] | None = None,
    repo_root: Path | None = None,
) -> None:
    def _ws() -> Path:
        if workspace_getter is not None:
            return workspace_getter().resolve()
        if repo_root is not None:
            return repo_root.resolve()
        return Path.cwd().resolve()

    def _root() -> Path:
        return repo_root.resolve() if repo_root is not None else _ws()

    async def data_profile(args: dict[str, Any]) -> str:
        src = _resolve_dataset_path(str(args["path"]), _ws(), _root())
        if src is None:
            return json.dumps({"ok": False, "error": f"Dataset not found: {args['path']}"}, indent=2)
        try:
            headers, rows = await asyncio.to_thread(load_dataset, src)
            prof = await asyncio.to_thread(profile_dataset, headers, rows, int(args.get("sample_rows") or 5))
            return json.dumps({"ok": True, "path": str(src), **prof}, indent=2, ensure_ascii=False)
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"ok": False, "error": str(exc)}, indent=2)

    async def data_analyze(args: dict[str, Any]) -> str:
        src = _resolve_dataset_path(str(args["path"]), _ws(), _root())
        if src is None:
            return json.dumps({"ok": False, "error": f"Dataset not found: {args['path']}"}, indent=2)
        try:
            headers, rows = await asyncio.to_thread(load_dataset, src)
            res = await asyncio.to_thread(
                analyze_dataset,
                headers,
                rows,
                str(args.get("group_by") or ""),
                str(args.get("value_column") or ""),
                str(args.get("agg") or "count"),
                str(args.get("filter_column") or ""),
                str(args.get("filter_contains") or ""),
                bool(args.get("sort_desc", True)),
                int(args.get("limit") or 25),
            )
            return json.dumps({"path": str(src), **res}, indent=2, ensure_ascii=False)
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"ok": False, "error": str(exc)}, indent=2)

    async def data_clean_export(args: dict[str, Any]) -> str:
        src = _resolve_dataset_path(str(args["path"]), _ws(), _root())
        if src is None:
            return json.dumps({"ok": False, "error": f"Dataset not found: {args['path']}"}, indent=2)
        try:
            fmt = str(args.get("format") or "").strip().lower().lstrip(".")
            if fmt not in ("csv", "xlsx"):
                raw_out = str(args.get("output_path") or "")
                fmt = "xlsx" if raw_out.lower().endswith(".xlsx") else "csv"
            default_name = f"cleaned_{src.stem}.{fmt}"
            out_path = _safe_output_path(str(args.get("output_path") or ""), _ws(), default_name)
            headers, rows = await asyncio.to_thread(load_dataset, src)
            res = await asyncio.to_thread(
                clean_and_export_dataset,
                headers,
                rows,
                out_path,
                bool(args.get("deduplicate", True)),
                bool(args.get("trim_whitespace", True)),
                bool(args.get("drop_empty_rows", True)),
            )
            if computer is not None and out_path.suffix.lower() == ".csv":
                await computer.preview_file(str(out_path), title=f"Cleaned: {out_path.name}")
            return json.dumps(res, indent=2, ensure_ascii=False)
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"ok": False, "error": str(exc)}, indent=2)

    async def data_dashboard(args: dict[str, Any]) -> str:
        src = _resolve_dataset_path(str(args["path"]), _ws(), _root())
        if src is None:
            return json.dumps({"ok": False, "error": f"Dataset not found: {args['path']}"}, indent=2)
        try:
            headers, rows = await asyncio.to_thread(load_dataset, src)
            title = str(args.get("title") or f"Data Dashboard — {src.stem}")
            doc = await asyncio.to_thread(
                build_dashboard_html,
                title,
                src.name,
                headers,
                rows,
                str(args.get("group_by") or ""),
                str(args.get("value_column") or ""),
            )
            default_name = f"dashboard_{src.stem}.html"
            out_path = _safe_output_path(str(args.get("output_path") or ""), _ws(), default_name)
            out_path.write_text(doc, encoding="utf-8")
            preview_ok = False
            if computer is not None:
                prev = await computer.open_url(out_path.as_uri())
                preview_ok = bool(prev.get("ok"))
            return json.dumps(
                {
                    "ok": True,
                    "dashboard_path": str(out_path),
                    "rows": len(rows),
                    "previewed_live": preview_ok,
                },
                indent=2,
            )
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"ok": False, "error": str(exc)}, indent=2)

    for spec in (
        ToolSpec(
            "data.profile",
            "Instantly profile any CSV, TSV, JSON, or Excel (.xlsx) dataset: row/column counts, duplicates, missing cell percentages, numeric stats (min/max/sum/mean/median), and top categories.",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Dataset path (supports uploads and active project files)"},
                    "sample_rows": {"type": "integer"},
                },
                "required": ["path"],
            },
            data_profile,
        ),
        ToolSpec(
            "data.analyze",
            "Run exact filter, group-by, count, sum, mean, median, min, or max analysis on any CSV, TSV, JSON, or Excel (.xlsx) dataset.",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "group_by": {"type": "string"},
                    "value_column": {"type": "string"},
                    "agg": {"type": "string", "description": "count, sum, mean, median, min, or max"},
                    "filter_column": {"type": "string"},
                    "filter_contains": {"type": "string"},
                    "sort_desc": {"type": "boolean"},
                    "limit": {"type": "integer"},
                },
                "required": ["path"],
            },
            data_analyze,
        ),
        ToolSpec(
            "data.clean_export",
            "Clean a CSV/TSV/JSON/XLSX dataset (trim whitespace, drop empty rows, deduplicate) and export as a clean CSV or formatted Excel (.xlsx) file inside the active project workspace.",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "output_path": {"type": "string"},
                    "format": {"type": "string", "description": "csv or xlsx"},
                    "deduplicate": {"type": "boolean"},
                    "trim_whitespace": {"type": "boolean"},
                    "drop_empty_rows": {"type": "boolean"},
                },
                "required": ["path"],
            },
            data_clean_export,
        ),
        ToolSpec(
            "data.dashboard",
            "Build a 100% offline dark-mode HTML visual dashboard (KPI cards, inline SVG bar chart, column quality bars, and table preview) from any CSV/TSV/JSON/XLSX dataset and open it live on the Agent Computer.",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "title": {"type": "string"},
                    "group_by": {"type": "string"},
                    "value_column": {"type": "string"},
                    "output_path": {"type": "string"},
                },
                "required": ["path"],
            },
            data_dashboard,
        ),
    ):
        registry.register(spec)
