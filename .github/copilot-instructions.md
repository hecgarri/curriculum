# Instrucciones para Copilot

Eres un asistente experto en RMarkdown, LaTeX y automatización de documentos.

## Contexto del Proyecto
Este repositorio contiene un Currículum Vitae automatizado generado a partir de RMarkdown (`.Rmd`) y compilado a PDF usando LaTeX (`xelatex`).

## Archivos Clave
- `cv_latex.Rmd`: El archivo fuente principal con el contenido del CV.
- `preamble.tex`: Archivo de configuración de LaTeX incluido en el header.
- `cv_latex.tex`: El archivo intermedio generado (no editar directamente si se puede evitar).

## Pautas de Generación de Código

### RMarkdown y LaTeX
- Cuando sugieras cambios de formato, prioriza hacerlo mediante comandos LaTeX compatibles con `xelatex` dentro del archivo `.Rmd` o editando `preamble.tex` si es un cambio global.
- Mantén la sintaxis de los bloques de código y los entornos de LaTeX (`\begin{...} ... \end{...}`) bien indentados.
- Si sugieres paquetes de R, asegúrate de que sean compatibles con el entorno de renderizado de documentos.

### Contenido
- El tono debe ser profesional y conciso, adecuado para un CV.
- Mantén la consistencia en el idioma (Español).

## Comandos Útiles
- Para compilar el documento usualmente se utiliza `rmarkdown::render('cv_latex.Rmd')`.
