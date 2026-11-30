import html
import json
import sys
from pathlib import Path


def main():
    input_path = Path(sys.argv[1] if len(sys.argv) > 1 else "pa11y-report.json")
    output_dir = Path(sys.argv[2] if len(sys.argv) > 2 else "pa11y-report")
    summary_path = Path(sys.argv[3]) if len(sys.argv) > 3 else None

    data = json.loads(input_path.read_text(encoding="utf-8"))
    results = data.get("results", {})
    total = data.get("total", len(results))
    passes = data.get("passes", 0)
    errors = data.get("errors", 0)

    output_dir.mkdir(parents=True, exist_ok=True)

    md_lines = [
        "## Acessibilidade (pa11y-ci — WCAG 2.2 / 2.1 AA)",
        "",
        f"- **Páginas auditadas:** {total}",
        f"- **Aprovadas sem erros:** {passes}",
        f"- **Total de erros encontrados:** {errors}",
        "",
        "| URL | Erros | Status |",
        "| --- | ---: | --- |",
    ]

    rows_html = []
    details_html = []

    for url, issues in results.items():
        count = len(issues)
        status = "Aprovada" if count == 0 else "Com falhas"
        md_lines.append(f"| `{url}` | {count} | {status} |")

        badge_class = "ok" if count == 0 else "fail"
        rows_html.append(
            f"<tr>"
            f"<td><code>{html.escape(url)}</code></td>"
            f"<td>{count}</td>"
            f"<td><span class='badge {badge_class}'>{status}</span></td>"
            f"</tr>"
        )

        if issues:
            items = []
            for issue in issues:
                items.append(
                    "<li>"
                    f"<strong>[{html.escape(str(issue.get('runner', 'pa11y')))}] "
                    f"{html.escape(str(issue.get('code', '')))}</strong>: "
                    f"{html.escape(str(issue.get('message', '')))}<br>"
                    f"<code>{html.escape(str(issue.get('context', '')))}</code><br>"
                    f"<code>{html.escape(str(issue.get('selector', '')))}</code>"
                    "</li>"
                )
            details_html.append(
                f"<section class='issue-box'>"
                f"<h3>{html.escape(url)}</h3>"
                f"<ul>{''.join(items)}</ul>"
                f"</section>"
            )

    if summary_path:
        with summary_path.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(md_lines) + "\n")

    report_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Relatório de Acessibilidade - iZone (pa11y-ci)</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 1000px; margin: 2rem auto; padding: 0 1rem; color: #141414; background: #fafafa; line-height: 1.5; }}
    h1, h2 {{ margin-top: 1.5rem; }}
    .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin: 1.5rem 0; }}
    .card {{ background: #fff; border: 1px solid #d4d4d4; border-radius: 8px; padding: 1rem; }}
    .card strong {{ display: block; font-size: 1.75rem; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; margin-top: 1rem; }}
    th, td {{ padding: 0.75rem; border: 1px solid #d4d4d4; text-align: left; }}
    th {{ background: #f0f0f0; }}
    .badge {{ display: inline-block; padding: 0.2rem 0.6rem; border-radius: 999px; font-weight: 700; font-size: 0.85rem; }}
    .ok {{ background: #e6f4ea; color: #137333; }}
    .fail {{ background: #fce8e6; color: #c5221f; }}
    .issue-box {{ background: #fff; border: 1px solid #f28b82; border-radius: 8px; padding: 1rem; margin-top: 1rem; }}
    code {{ word-break: break-all; }}
  </style>
</head>
<body>
  <main>
    <h1>Relatório de Acessibilidade — iZone</h1>
    <p>Verificação automatizada executada via <strong>pa11y-ci</strong> (runners <code>axe</code> e <code>htmlcs</code>, padrão <code>WCAG2AA</code>).</p>

    <div class="summary">
      <div class="card"><span>Páginas auditadas</span><strong>{total}</strong></div>
      <div class="card"><span>Aprovadas</span><strong>{passes}</strong></div>
      <div class="card"><span>Erros encontrados</span><strong>{errors}</strong></div>
    </div>

    <h2>Resultado por página</h2>
    <table>
      <thead>
        <tr><th>URL</th><th>Erros</th><th>Status</th></tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>

    {"<h2>Detalhes das ocorrências</h2>" + "".join(details_html) if details_html else "<p>Nenhuma violação automática encontrada nas rotas auditadas.</p>"}
  </main>
</body>
</html>
"""
    (output_dir / "index.html").write_text(report_html, encoding="utf-8")


if __name__ == "__main__":
    main()
