"""Generar datos y PDF de una misma revisión, sin modificar el CV histórico."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

ROOT = Path(__file__).resolve().parents[1]


def latex(value):
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
        "\n": "\n\n",
    }
    return "".join(replacements.get(char, char) for char in str(value))


def load_data(path):
    data = json.loads(Path(path).read_text())
    schema = json.loads((ROOT / "data/cv.schema.json").read_text())
    Draft202012Validator(schema).validate(data)
    return data


def revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def clean_revision():
    changes = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT, text=True
    )
    if changes:
        raise ValueError("Confirma los cambios en Git antes de preparar una publicación.")
    return revision()


def build(data_path, output, version, font, engine, tex_only=False):
    # La versión es deliberada, nunca depende de la fecha del equipo.
    from datetime import date

    if date.fromisoformat(version).isoformat() != version:
        raise ValueError("La versión debe usar YYYY-MM-DD.")
    if not re.fullmatch(r"[\w .-]+", font):
        raise ValueError("Nombre de fuente inválido.")
    data = load_data(data_path)
    if not tex_only and Path(data_path).resolve() != (ROOT / "data/cv.json").resolve():
        raise ValueError("Una publicación debe usar data/cv.json del repositorio.")
    commit = revision() if tex_only else clean_revision()
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "manifest.json").unlink(missing_ok=True)
    data = {**data, "version": version}
    # El esquema fuente no contiene metadatos de una compilación concreta.
    (output / "cv.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    env = Environment(
        loader=FileSystemLoader(ROOT / "templates"),
        undefined=StrictUndefined,
        block_start_string="((*",
        block_end_string="*))",
        variable_start_string="(((",
        variable_end_string=")))",
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["tex"] = latex
    preamble = (
        (ROOT / "preamble.tex")
        .read_text()
        .replace(r"\setmainfont{Trebuchet MS}", "\\setmainfont{" + font + "}")
    )
    tex = env.get_template("cv.tex.j2").render(cv=data, preamble=preamble)
    (output / "cv.tex").write_text(tex)
    if tex_only:
        print(f"Fuentes para revisión: {output}; todavía no es una publicación.")
        return
    executable = shutil.which(engine)
    if not executable:
        raise ValueError(f"No se encuentra el motor {engine}.")
    if Path(engine).name == "tectonic":
        command = [
            executable,
            "--untrusted",
            "--outdir",
            str(output.resolve()),
            str((output / "cv.tex").resolve()),
        ]
    else:
        command = [
            executable,
            "-no-shell-escape",
            "-halt-on-error",
            "-interaction=nonstopmode",
            f"-output-directory={output.resolve()}",
            str((output / "cv.tex").resolve()),
        ]
    (output / "manifest.json").unlink(missing_ok=True)
    epoch = subprocess.check_output(
        ["git", "show", "-s", "--format=%ct", commit], cwd=ROOT, text=True
    ).strip()
    subprocess.run(
        command,
        check=True,
        cwd=ROOT,
        env={**os.environ, "SOURCE_DATE_EPOCH": epoch, "FORCE_SOURCE_DATE": "1"},
    )
    pdf = output / "cv.pdf"
    if not pdf.read_bytes().startswith(b"%PDF-"):
        raise ValueError("El motor no generó un PDF válido.")
    # Hash del contenido distingue reconstrucciones del mismo commit con otra fuente/motor.
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    release = f"releases/{version}-{commit[:12]}-{digest[:12]}"
    manifest = {
        "schema_version": 1,
        "version": version,
        "source_commit": commit,
        "font": font,
        "engine": Path(engine).name,
    }
    for name in ("data", "pdf"):
        path = output / ("cv.json" if name == "data" else "cv.pdf")
        manifest[name] = {
            "path": f"{release}/{path.name}",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Versión {version} generada en {output}; no se publicó en GCP.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/cv.json")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--version", required=True)
    parser.add_argument("--font", default="Trebuchet MS")
    parser.add_argument("--engine", default="xelatex")
    parser.add_argument(
        "--tex-only",
        "--dry-run",
        dest="tex_only",
        action="store_true",
        help="Revisar fuentes sin compilar ni publicar",
    )
    args = parser.parse_args()
    try:
        build(args.data, args.output, args.version, args.font, args.engine, args.tex_only)
    except ValidationError:
        print("Los datos del CV no cumplen el contrato; revisa data/cv.json.", file=sys.stderr)
        return 1
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"No se pudo generar el CV: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
