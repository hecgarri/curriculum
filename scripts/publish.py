"""Publicar artefactos inmutables y actualizar el puntero al finalizar."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from jsonschema.exceptions import ValidationError

from scripts.build import clean_revision

BUCKET = "blog-media-hectorgarrido"
PREFIX = "cv/"


def read_release(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["schema_version"] != 1 or not re.fullmatch(
        r"[0-9a-f]{40}", manifest["source_commit"]
    ):
        raise ValueError("Manifiesto incompatible.")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", manifest["version"]):
        raise ValueError("Versión inválida.")
    release = None
    files = {}
    for key, filename in (("data", "cv.json"), ("pdf", "cv.pdf")):
        item = manifest[key]
        if not re.fullmatch(
            rf"releases/{manifest['version']}-{manifest['source_commit'][:12]}-[0-9a-f]{{12}}/{filename}",
            item["path"],
        ):
            raise ValueError("Ruta de publicación inválida.")
        parent = item["path"].rsplit("/", 1)[0]
        if release is not None and release != parent:
            raise ValueError("El JSON y el PDF deben pertenecer a la misma versión.")
        release = parent
        content = (directory / filename).read_bytes()
        if hashlib.sha256(content).hexdigest() != item["sha256"]:
            raise ValueError(f"El archivo {filename} cambió después de generarse.")
        files[key] = content
    data = json.loads(files["data"])
    if data.pop("version") != manifest["version"]:
        raise ValueError("Versión de datos inconsistente.")
    # Validar con el mismo esquema utilizado por el generador.
    from jsonschema import Draft202012Validator

    from scripts.build import ROOT

    Draft202012Validator(json.loads((ROOT / "data/cv.schema.json").read_text())).validate(data)
    if not files["pdf"].startswith(b"%PDF-"):
        raise ValueError("PDF inválido.")
    return manifest, files


def publish(directory, client, apply=False, allow_historical=False):
    manifest, files = read_release(directory)
    commit = clean_revision()
    if not allow_historical and manifest["source_commit"] != commit:
        raise ValueError("La publicación debe corresponder al commit actual y limpio.")
    print(f"Destino: gs://{BUCKET}/{PREFIX}current.json; versión {manifest['version']}")
    if not apply:
        print("Simulación: no se realizaron escrituras en Cloud Storage.")
        return
    bucket = client.bucket(BUCKET)
    pointer = bucket.blob(PREFIX + "current.json")
    # Capturar la generación ANTES de subir: otro publicador nunca se sobrescribe a ciegas.
    generation = 0
    if pointer.exists():
        pointer.reload()
        generation = int(pointer.generation)
    for key, content in files.items():
        blob = bucket.blob(PREFIX + manifest[key]["path"])
        if not blob.exists():
            blob.cache_control = "public,max-age=31536000,immutable"
            blob.upload_from_string(
                content,
                content_type="application/json" if key == "data" else "application/pdf",
                if_generation_match=0,
            )
        # Confirmar la integridad remota antes de hacer visible una versión.
        if hashlib.sha256(blob.download_as_bytes()).hexdigest() != manifest[key]["sha256"]:
            raise ValueError(
                "El objeto remoto difiere del artefacto local; no se actualizó current.json."
            )
    snapshot = bucket.blob(PREFIX + manifest["data"]["path"].rsplit("/", 1)[0] + "/manifest.json")
    encoded = (json.dumps(manifest, indent=2) + "\n").encode()
    if not snapshot.exists():
        snapshot.cache_control = "public,max-age=31536000,immutable"
        snapshot.upload_from_string(encoded, content_type="application/json", if_generation_match=0)
    elif snapshot.download_as_bytes() != encoded:
        raise ValueError("La versión ya existe con otro manifiesto.")
    pointer.cache_control = "no-cache,max-age=0,must-revalidate"
    pointer.upload_from_string(
        encoded, content_type="application/json", if_generation_match=generation
    )
    print(f"Publicado: https://storage.googleapis.com/{BUCKET}/{PREFIX}current.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("dist"))
    parser.add_argument("--apply", action="store_true", help="Publicar la versión revisada")
    parser.add_argument("--dry-run", action="store_true", help="Simulación explícita, sin GCP")
    args = parser.parse_args()
    if args.apply and args.dry_run:
        parser.error("Usa --apply o --dry-run, no ambos.")
    try:
        # ADC solo se usa al publicar; no se leen ni imprimen credenciales.
        client = None
        if args.apply:
            from google.cloud import storage

            client = storage.Client(project="blog-479107")
        publish(args.directory, client, apply=args.apply)
    except ValidationError:
        print("Los datos del CV no cumplen el contrato; no se publicó la versión.", file=sys.stderr)
        return 1
    except (ValueError, OSError, KeyError) as error:
        print(f"No se pudo publicar el CV: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
