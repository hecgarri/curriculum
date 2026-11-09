"""Coherencia de artefactos y fallos de publicación sin credenciales ni red."""

import copy
import hashlib
import json
from unittest.mock import MagicMock

import pytest

from scripts import build, publish


@pytest.fixture
def release(tmp_path, monkeypatch):
    commit = "a" * 40
    data = {**build.load_data(build.ROOT / "data/cv.json"), "version": "2026-11-09"}
    content = (json.dumps(data, ensure_ascii=False) + "\n").encode()
    pdf = b"%PDF-1.7\nprueba"
    digest = hashlib.sha256(pdf).hexdigest()
    manifest = {"schema_version": 1, "version": "2026-11-09", "source_commit": commit}
    for key, filename, value in [("data", "cv.json", content), ("pdf", "cv.pdf", pdf)]:
        (tmp_path / filename).write_bytes(value)
        manifest[key] = {
            "path": f"releases/2026-11-09-{commit[:12]}-{digest[:12]}/{filename}",
            "sha256": hashlib.sha256(value).hexdigest(),
        }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(publish, "clean_revision", lambda: commit)
    return tmp_path, manifest, {"data": content, "pdf": pdf}


def test_dry_run_never_contacts_storage(release):
    directory, _, _ = release
    publish.publish(directory, None)


def test_modified_file_is_rejected_before_storage(release):
    directory, _, _ = release
    (directory / "cv.pdf").write_bytes(b"otro contenido")
    with pytest.raises(ValueError, match="cambió"):
        publish.publish(directory, None)


def test_pointer_changes_last_with_compare_and_swap(release):
    directory, manifest, files = release
    client = MagicMock()
    bucket = client.bucket.return_value
    blobs = {}
    pointer = MagicMock()
    pointer.exists.return_value = True
    pointer.generation = 42
    blobs["cv/current.json"] = pointer
    for key, content in files.items():
        blob = MagicMock()
        blob.exists.return_value = False
        blob.download_as_bytes.return_value = content
        blobs["cv/" + manifest[key]["path"]] = blob
    snapshot = MagicMock()
    snapshot.exists.return_value = False
    blobs["cv/" + manifest["data"]["path"].rsplit("/", 1)[0] + "/manifest.json"] = snapshot
    bucket.blob.side_effect = blobs.__getitem__
    publish.publish(directory, client, apply=True)
    assert pointer.upload_from_string.call_args.kwargs["if_generation_match"] == 42
    for key in files:
        assert (
            blobs["cv/" + manifest[key]["path"]].upload_from_string.call_args.kwargs[
                "if_generation_match"
            ]
            == 0
        )


def test_remote_corruption_never_promotes_pointer(release):
    directory, _, _ = release
    client = MagicMock()
    pointer, corrupted = MagicMock(), MagicMock()
    pointer.exists.return_value = False
    corrupted.exists.return_value = True
    corrupted.download_as_bytes.return_value = b"corrupto"
    client.bucket.return_value.blob.side_effect = [pointer, corrupted]
    with pytest.raises(ValueError, match="remoto difiere"):
        publish.publish(directory, client, apply=True)
    pointer.upload_from_string.assert_not_called()


def test_manifest_cannot_escape_release_prefix(release):
    directory, manifest, _ = release
    manifest = copy.deepcopy(manifest)
    manifest["data"]["path"] = "../otro.json"
    (directory / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="Ruta"):
        publish.read_release(directory)


def test_latex_escapes_content_instead_of_executing_commands():
    assert build.latex(r"50% & R_2 \input{archivo}") == (
        r"50\% \& R\_2 \textbackslash{}input\{archivo\}"
    )


def test_template_preserves_all_sections_and_unicode(tmp_path):
    build.build(
        build.ROOT / "data/cv.json",
        tmp_path,
        "2026-11-09",
        "Liberation Sans",
        "xelatex",
        tex_only=True,
    )
    tex = (tmp_path / "cv.tex").read_text()
    for heading in [
        "Habilidades Técnicas",
        "Experiencia Profesional",
        "Educación",
        "Proyectos",
        "Certificaciones y Cursos",
        "Publicaciones Académicas",
    ]:
        assert heading in tex
    assert r"\begin{paracol}{2}" in tex
    assert "Héctor Garrido Henríquez" in tex
    assert not (tmp_path / "manifest.json").exists()


def test_dirty_repository_cannot_generate_publishable_release(tmp_path, monkeypatch):
    def dirty():
        raise ValueError("Confirma los cambios")

    monkeypatch.setattr(build, "clean_revision", dirty)
    with pytest.raises(ValueError, match="Confirma"):
        build.build(build.ROOT / "data/cv.json", tmp_path, "2026-11-09", "Trebuchet MS", "xelatex")


def test_restore_rejects_external_path_before_reading(monkeypatch):
    from scripts import restore

    fetch = MagicMock()
    monkeypatch.setattr(restore, "download", fetch)
    with pytest.raises(ValueError, match="ruta"):
        restore.restore("https://otro.example/manifest.json")
    fetch.assert_not_called()


def test_restore_validates_existing_artifacts_before_promoting(release, monkeypatch):
    from scripts import restore

    directory, manifest, files = release
    encoded = (directory / "manifest.json").read_bytes()
    content = {manifest["data"]["path"]: files["data"], manifest["pdf"]["path"]: files["pdf"]}
    path = manifest["data"]["path"].rsplit("/", 1)[0] + "/manifest.json"
    content[path] = encoded
    monkeypatch.setattr(restore, "download", content.__getitem__)
    promote = MagicMock()
    monkeypatch.setattr(restore, "publish", promote)
    restore.restore(path)
    assert promote.call_args.kwargs == {"apply": False, "allow_historical": True}
