"""Validate the enhanced lab, writing only to tmp, never to the original notebook."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import nbformat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.verify_integrity import verify


def validate(in_process=False):
    verify()
    path = ROOT / "notebooks/Building AI Agents from Scratch - Enhanced Multi-Agent System.ipynb"
    notebook = nbformat.read(path, as_version=4)
    nbformat.validate(notebook)
    if in_process:
        namespace = {"__name__": "__main__"}
        for i, cell in enumerate(notebook.cells):
            if cell.cell_type == "code":
                output = StringIO()
                with redirect_stdout(output):
                    exec(compile(cell.source, f"enhanced-cell-{i}", "exec"), namespace)
                cell.execution_count = sum(c.cell_type == "code" for c in notebook.cells[:i + 1])
                cell.outputs = [nbformat.v4.new_output("stream", name="stdout", text=output.getvalue())]
        method = "in-process sequential Python (no Jupyter kernel transport)"
    else:
        from nbclient import NotebookClient
        NotebookClient(notebook, timeout=120, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}}).execute()
        method = "nbclient Jupyter kernel"
    output_path = ROOT / "tmp/enhanced.executed.ipynb"
    output_path.parent.mkdir(exist_ok=True)
    nbformat.write(notebook, output_path)
    verify()
    report = {"format": "valid nbformat v4", "execution": method, "code_cells_executed": sum(c.cell_type == "code" for c in notebook.cells), "errors": 0, "outputs": "tmp/enhanced.executed.ipynb (local only)"}
    (ROOT / "docs/notebook-validation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--in-process", action="store_true", help="Fallback for environments that block local Jupyter sockets")
    validate(parser.parse_args().in_process)
