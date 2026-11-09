"""Volver a una versión histórica sin borrar ni reconstruir documentos."""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.request import HTTPRedirectHandler, build_opener

from jsonschema.exceptions import ValidationError

from scripts.publish import BUCKET, PREFIX, publish, read_release

ROOT_URL = f"https://storage.googleapis.com/{BUCKET}/{PREFIX}"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def download(path):
    with build_opener(NoRedirect()).open(ROOT_URL + path, timeout=10) as response:
        content = response.read(5_000_001)
    if len(content) > 5_000_000:
        raise ValueError("El artefacto excede el límite de recuperación.")
    return content


def restore(path, apply=False):
    if not re.fullmatch(
        r"releases/\d{4}-\d{2}-\d{2}-[0-9a-f]{12}-[0-9a-f]{12}/manifest.json", path
    ):
        raise ValueError("Selecciona la ruta de un manifiesto histórico del CV.")
    encoded = download(path)
    manifest = json.loads(encoded)
    # Fijar las rutas al directorio solicitado antes de hacer nuevas peticiones.
    directory = path.rsplit("/", 1)[0]
    for key, filename in [("data", "cv.json"), ("pdf", "cv.pdf")]:
        if manifest[key]["path"] != f"{directory}/{filename}":
            raise ValueError("El manifiesto referencia otra versión.")
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        (root / "manifest.json").write_bytes(encoded)
        for key, filename in [("data", "cv.json"), ("pdf", "cv.pdf")]:
            (root / filename).write_bytes(download(manifest[key]["path"]))
        read_release(root)
        client = None
        if apply:
            from google.cloud import storage

            client = storage.Client(project="blog-479107")
        publish(root, client, apply=apply, allow_historical=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest", required=True, help="Ruta relativa releases/.../manifest.json"
    )
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.apply and args.dry_run:
        parser.error("Usa --apply o --dry-run, no ambos.")
    try:
        restore(args.manifest, apply=args.apply)
    except ValidationError:
        print("Los datos históricos no cumplen el contrato; no se modificó el CV.", file=sys.stderr)
        return 1
    except (ValueError, KeyError, OSError) as error:
        print(f"No se pudo recuperar el CV: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
