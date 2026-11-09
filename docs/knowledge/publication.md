---
type: architecture
title: CV versionado y publicación en Cloud Storage
status: publicado
---
# Una fuente editorial para web y PDF

El autor eligió `curriculum` como fuente versionada y Cloud Storage como enlace con el blog. `data/cv.json` contiene los datos públicos; el esquema impide campos desconocidos. La importación inicial conserva la propuesta de revisión local del blog, ya alineada con LinkedIn, y sus proyectos y publicaciones. El historial del repositorio conserva el RMarkdown anterior sin modificaciones.

Python y Jinja2 generan LaTeX usando el preámbulo original, con colores, comandos de habilidades y dos columnas. No se ejecuta R. El CLI usa Trebuchet MS por defecto y falla si falta; no cambia de fuente silenciosamente. CI y la revisión en Linux usan explícitamente Liberation Sans, una alternativa libre, registrada en el manifiesto. Su tipografía requiere revisión visual del autor antes de publicar.

## Contrato v1

`cv.json` añade una `version` YYYY-MM-DD al documento fuente. Conserva las colecciones públicas del endpoint del blog y añade `profile`. No contiene IDs internos de PostgreSQL. `cv.pdf` se produce con los mismos datos. El manifiesto registra `schema_version`, versión, commit completo, fuente, motor y rutas/hash SHA-256 de ambos artefactos.

Destino existente: `gs://blog-media-hectorgarrido/cv/`. Cada publicación usa `releases/<versión>-<commit12>-<hashPDF12>/`. Los artefactos y su `manifest.json` se crean con precondición de inexistencia, se comprueban remotamente y nunca se sobrescriben. `current.json` se actualiza al final con la generación previamente observada. Una carrera o un fallo deja vigente la versión anterior. Dos reconstrucciones con contenido PDF distinto tienen rutas distintas.

Solo `python -m scripts.publish --apply` publica. Sin ese argumento es una simulación que no autentica ni consulta GCP. No se crean buckets, ACL ni servicios. El publicador se limita al bucket y prefijo fijados en código.

## Operación

1. Editar datos, ejecutar `uv run make check`, revisar con `--tex-only` y confirmar los cambios en Git.
2. Generar una publicación desde el commit limpio: `uv run python -m scripts.build --version YYYY-MM-DD`. Instalar XeLaTeX y Trebuchet MS por una vía autorizada, o indicar explícitamente una fuente instalada y `--engine`.
3. Revisar `dist/cv.pdf` y `dist/cv.json`; ensayar `uv run python -m scripts.publish --dry-run`.
4. Publicar manualmente con el workflow `Generar y publicar CV`, desde `main`, indicando versión y `publish=true`. Cada ejecución valida, genera artefactos y solo entonces entra al entorno GitHub `production`. El entorno debe configurarse con revisión requerida y acceso exclusivo a main antes de habilitar la primera publicación.

La autenticación usa OIDC/WIF sin claves permanentes ni Secret Manager. Su Terraform vive en `blog_project`, con confianza limitada al ID del repositorio y propietario, rama main, workflow exacto, evento manual y entorno production. El autor aprobó explícitamente su aplicación: el 2026-11-09 UTC se crearon los ocho recursos previstos, sin modificar ni eliminar recursos existentes.

El autor autorizó completar la publicación el 2026-11-09. El workflow [42555378119](https://github.com/hecgarri/curriculum/actions/runs/42555378119) generó la revisión desde `72013b9`; se comprobaron el PDF de cuatro páginas, el JSON y sus hashes. El workflow manual [42555652656](https://github.com/hecgarri/curriculum/actions/runs/42555652656), aprobado bajo esa autorización, publicó la versión `2026-11-09` en `releases/2026-11-09-72013b973807-c931ad5fdc96/`. Se comprobaron anónimamente ambos archivos públicos y sus hashes. El PDF histórico de febrero permanece intacto.

El blog verifica integridad y contrato, sirve el contenido desde memoria durante cinco minutos y enlaza el PDF público de esa misma versión. Una instancia que ya tenga una versión válida puede reutilizarla hasta 24 horas ante fallos; los reintentos se limitan a uno por minuto. Una instancia nueva sin copia válida devuelve 503 si falla Storage; no mezcla datos antiguos de DB con el PDF nuevo.

## Activación y recuperación

El plan de permisos está aplicado y los artefactos publicados y comprobados. El blog activa `CV_MANIFEST_URL` al desplegar su frontend y backend revisados mediante el flujo Terraform. No requiere cambios en PostgreSQL.

Para volver atrás, seleccionar un `manifest.json` histórico, comprobar sus artefactos y sustituir solamente `current.json` con una escritura condicionada por su generación. Esta recuperación es operativa y deliberada; no elimina versiones ni reutiliza la URL histórica `cv/cv_hector.pdf`. El procedimiento automatizado está en `scripts.restore`.

No se añade un servicio permanente. Las peticiones de Storage y la transferencia siguen teniendo costo; la caché reduce lecturas y no garantiza un techo monetario. Los artefactos de Actions expiran a los 14 días; las versiones públicas se conservan hasta una decisión explícita de limpieza.

## Validación inicial

Diez pruebas de generación, integridad, publicación condicionada, simulación y recuperación pasan sin credenciales ni GCP. Ruff y el formato pasan. Se compiló un PDF de cuatro páginas con Tectonic 0.17.0 y Liberation Sans, con revisión visual de la primera página. El blog valida el mismo contrato y su plan de ocho altas de identidad/permisos ya fue autorizado y aplicado, sin modificar ni eliminar infraestructura existente.
