# Instrucciones para agentes

- `data/cv.json` es la fuente editorial del CV. Conservar literalmente el contenido salvo cambios autorizados por el autor; LinkedIn es referencia, no una fuente que se consulta automáticamente.
- `preamble.tex` conserva el diseño original. `templates/cv.tex.j2` lo usa para generar PDF con Python y XeLaTeX o Tectonic. RMarkdown es una referencia histórica.
- No añadir datos de contacto privados ni credenciales. Los datos del CV y los artefactos publicados son públicos.
- Publicar solo manualmente una revisión limpia y confirmada en Git. No publicar desde PR ni modificar infraestructura mediante el publicador.
- La infraestructura y los permisos viven exclusivamente en Terraform en `blog_project/infra/`. No crear buckets ni modificar ACL desde aquí.
- Ejecutar `uv run make check` antes de confirmar cambios. Trabajar en un worktree con `gitctl`; terminar en commits locales sin push salvo petición explícita.
- Consultar `docs/knowledge/index.md` y actualizar los conceptos afectados y el historial antes de cada commit.
