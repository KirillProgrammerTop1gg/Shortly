"""Generate SVG comparison charts for the Shortly prompt compression report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def escape_xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_horizontal_bar_chart(
    title: str,
    subtitle: str,
    rows: list[tuple[str, float, str, str]],
    x_label: str,
    max_val: float | None = None,
) -> str:
    width = 760
    left = 200
    right = 90
    top = 70
    row_h = 38
    height = top + len(rows) * row_h + 55
    plot_w = width - left - right
    upper = max_val or max((val for _, val, _, _ in rows), default=1.0) or 1.0

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="24" y="30" font-family="sans-serif" font-size="18" font-weight="700" fill="#111827">{escape_xml(title)}</text>',
        f'<text x="24" y="50" font-family="sans-serif" font-size="12" fill="#4b5563">{escape_xml(subtitle)}</text>',
    ]
    for index, (label, val, val_text, color) in enumerate(rows):
        y = top + index * row_h
        bar_w = max(2.0, (val / upper) * plot_w) if val > 0 else 0.0
        lines.append(
            f'<text x="{left - 12}" y="{y + 20}" text-anchor="end" font-family="sans-serif" font-size="13" fill="#1f2937">{escape_xml(label)}</text>'
        )
        lines.append(
            f'<rect x="{left}" y="{y + 5}" width="{plot_w}" height="22" rx="4" fill="#f3f4f6"/>'
        )
        if bar_w > 0:
            lines.append(
                f'<rect x="{left}" y="{y + 5}" width="{bar_w:.1f}" height="22" rx="4" fill="{color}"/>'
            )
        lines.append(
            f'<text x="{left + bar_w + 8:.1f}" y="{y + 20}" font-family="sans-serif" font-size="12" font-weight="600" fill="#111827">{escape_xml(val_text)}</text>'
        )
    lines.append(
        f'<text x="{left + plot_w / 2:.1f}" y="{height - 16}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#4b5563">{escape_xml(x_label)}</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def build_subtask_savings_chart(sweep: list[dict[str, Any]]) -> str:
    width = 760
    height = 380
    left = 80
    right = 40
    top = 70
    bottom = 60
    plot_w = width - left - right
    plot_h = height - top - bottom

    ks = [row["subtask_count"] for row in sweep]
    diffs = [row["dict_vs_rule_cleanup_saved_tokens"] for row in sweep]
    min_y = min(min(diffs), -25.0)
    max_y = max(max(diffs), 25.0)
    span_y = max_y - min_y or 1.0
    min_x, max_x = min(ks), max(ks)
    span_x = (max_x - min_x) or 1

    def x_pos(k: float) -> float:
        return left + ((k - min_x) / span_x) * plot_w

    def y_pos(v: float) -> float:
        return top + (1.0 - (v - min_y) / span_y) * plot_h

    zero_y = y_pos(0.0)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="24" y="30" font-family="sans-serif" font-size="18" font-weight="700" fill="#111827">Економія токенів словника залежно від кількості підзадач (K)</text>',
        '<text x="24" y="50" font-family="sans-serif" font-size="12" fill="#4b5563">Порівняння dictionary vs rule_cleanup (токенізатор Qwen2.5-0.5B-Instruct); > 0 означає економію</text>',
        f'<line x1="{left}" y1="{zero_y:.1f}" x2="{width - right}" y2="{zero_y:.1f}" stroke="#9ca3af" stroke-dasharray="5,4" stroke-width="1.5"/>',
        f'<text x="{left - 8}" y="{zero_y + 4:.1f}" text-anchor="end" font-family="sans-serif" font-size="11" fill="#4b5563">0</text>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height - bottom}" stroke="#d1d5db" stroke-width="1"/>',
        f'<line x1="{left}" y1="{height - bottom}" x2="{width - right}" y2="{height - bottom}" stroke="#d1d5db" stroke-width="1"/>',
    ]

    points = " ".join(f"{x_pos(k):.1f},{y_pos(d):.1f}" for k, d in zip(ks, diffs))
    lines.append(
        f'<polyline fill="none" stroke="#2563eb" stroke-width="2.5" points="{points}"/>'
    )
    for k, d in zip(ks, diffs):
        cx = x_pos(k)
        cy = y_pos(d)
        color = "#16a34a" if d > 0 else "#dc2626"
        lines.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5" fill="{color}"/>')
        dy = -10 if d >= 0 else 16
        lines.append(
            f'<text x="{cx:.1f}" y="{cy + dy:.1f}" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="600" fill="{color}">{d:+.1f}</text>'
        )
        lines.append(
            f'<text x="{cx:.1f}" y="{height - bottom + 18}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#374151">K={k}</text>'
        )

    lines.append(
        f'<text x="{left + plot_w / 2:.1f}" y="{height - 16}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#4b5563">Кількість підзадач у запиті (K)</text>'
    )
    lines.append(
        f'<text x="20" y="{top + plot_h / 2:.1f}" transform="rotate(-90 20 {top + plot_h / 2:.1f})" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#4b5563">Зекономлені токени (clean − dict)</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path("results/charts"))
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    squad_summary = json.loads(Path("results/cpu-full/squad-summary.json").read_text())
    ext_summary = json.loads(Path("results/cpu-full/extraction-summary.json").read_text())
    sweep = json.loads(Path("results/subtasks-token-sweep.json").read_text())

    palette = {
        "baseline": "#6b7280",
        "whitespace": "#0ea5e9",
        "rule_cleanup": "#16a34a",
        "bm25": "#2563eb",
        "dictionary": "#dc2626",
    }

    squad_quality_rows = [
        (
            row["method"],
            row["quality"] * 100.0,
            f"{row['quality']*100:.1f}% EM (F1={row['token_f1']*100:.1f}%, {row['mean_input_tokens']:.0f} tok)",
            palette.get(row["method"], "#4b5563"),
        )
        for row in sorted(squad_summary, key=lambda r: r["quality"], reverse=True)
    ]
    (args.out_dir / "squad_quality_vs_method.svg").write_text(
        build_horizontal_bar_chart(
            "SQuAD 2.0 (n=100): якість відповідей за методами стиснення",
            "Точний збіг (EM, із урахуванням UNKNOWN для невідповіданих), F1 і середні вхідні токени",
            squad_quality_rows,
            "Exact Match (%)",
            max_val=40.0,
        ),
        encoding="utf-8",
    )

    ext_rows = [
        (
            row["method"],
            row["value_recall"] * 100.0,
            f"{row['value_recall']*100:.1f}% recall (JSON={row['valid_json']*100:.1f}%, {row['mean_input_tokens']:.0f} tok)",
            palette.get(row["method"], "#4b5563"),
        )
        for row in sorted(ext_summary, key=lambda r: r["value_recall"], reverse=True)
    ]
    (args.out_dir / "extraction_quality_vs_method.svg").write_text(
        build_horizontal_bar_chart(
            "Structured Extraction (n=60): повнота значень і валідність JSON",
            "Повнота витягнутих значень (value recall), валідність JSON після зняття маркерів коду та вхідні токени",
            ext_rows,
            "Value Recall (%)",
            max_val=80.0,
        ),
        encoding="utf-8",
    )

    (args.out_dir / "subtask_dictionary_breakeven.svg").write_text(
        build_subtask_savings_chart(sweep),
        encoding="utf-8",
    )

    cpu_squad = {
        row["method"]: row
        for row in json.loads(Path("results/cpu-test/squad-summary.json").read_text())
    }
    cpu_ext = {
        row["method"]: row
        for row in json.loads(Path("results/cpu-test/extraction-summary.json").read_text())
    }
    rewrite_rows = [
        (
            "SQuAD baseline",
            cpu_squad["baseline"]["mean_total_tokens"],
            f"{cpu_squad['baseline']['mean_total_tokens']:.1f} tok (EM={cpu_squad['baseline']['quality']*100:.0f}%)",
            "#6b7280",
        ),
        (
            "SQuAD rule_cleanup",
            cpu_squad["rule_cleanup"]["mean_total_tokens"],
            f"{cpu_squad['rule_cleanup']['mean_total_tokens']:.1f} tok (EM={cpu_squad['rule_cleanup']['quality']*100:.0f}%)",
            "#16a34a",
        ),
        (
            "SQuAD llm_rewrite (total)",
            cpu_squad["baseline+local_llm_rewrite"]["mean_total_tokens"],
            f"{cpu_squad['baseline+local_llm_rewrite']['mean_total_tokens']:.1f} tok (EM=0%, ans_in=36.5)",
            "#dc2626",
        ),
        (
            "Extract baseline",
            cpu_ext["baseline"]["mean_total_tokens"],
            f"{cpu_ext['baseline']['mean_total_tokens']:.1f} tok (VR={cpu_ext['baseline']['value_recall']*100:.1f}%)",
            "#6b7280",
        ),
        (
            "Extract rule_cleanup",
            cpu_ext["rule_cleanup"]["mean_total_tokens"],
            f"{cpu_ext['rule_cleanup']['mean_total_tokens']:.1f} tok (VR={cpu_ext['rule_cleanup']['value_recall']*100:.1f}%)",
            "#16a34a",
        ),
        (
            "Extract llm_rewrite (total)",
            cpu_ext["baseline+local_llm_rewrite"]["mean_total_tokens"],
            f"{cpu_ext['baseline+local_llm_rewrite']['mean_total_tokens']:.1f} tok (VR={cpu_ext['baseline+local_llm_rewrite']['value_recall']*100:.1f}%)",
            "#dc2626",
        ),
    ]
    (args.out_dir / "llm_rewrite_token_overhead.svg").write_text(
        build_horizontal_bar_chart(
            "Накладні витрати токенів для local_llm_rewrite (пілот n=10)",
            "Сумарні токени (компресор вхід+вихід + основна модель вхід+вихід) у порівнянні з baseline і rule_cleanup",
            rewrite_rows,
            "Сумарні токени на запит",
        ),
        encoding="utf-8",
    )
    print(f"Wrote SVG charts to {args.out_dir}")


if __name__ == "__main__":
    main()
