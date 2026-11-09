# Currículum Vitae Automatizado

> Integración actual: `data/cv.json` es la fuente versionada del CV. Python genera el PDF con el preámbulo LaTeX original y publica JSON + PDF en Cloud Storage para el blog. El RMarkdown que se describe más abajo se conserva como referencia histórica. Consulta [el contrato y la operación](docs/knowledge/publication.md).

```bash
uv sync --locked
uv run make check
# Revisar fuentes antes de confirmar cambios:
uv run python -m scripts.build --version 2026-11-09 --tex-only
# Después de confirmar en Git, con XeLaTeX y Trebuchet MS instalados:
uv run python -m scripts.build --version 2026-11-09
# Linux con fuente alternativa elegida explícitamente:
uv run python -m scripts.build --version 2026-11-09 --font 'Liberation Sans' --engine tectonic
uv run python -m scripts.publish --dry-run
```

El workflow manual puede generar y publicar desde `main`; requiere activar primero los permisos Terraform y revisar el PDF. No se publican cambios automáticamente al hacer push. No se instala ni ejecuta R para este nuevo flujo.

Este repositorio contiene mi currículum vitae profesional generado automáticamente desde **RMarkdown** y compilado a PDF con **XeLaTeX**.

## 📄 Descripción

El CV está diseñado con un layout moderno de **dos columnas**, tipografía profesional (Trebuchet MS) y un tema corporativo en tonos azul marino y grises. El documento se genera a partir de un archivo fuente en RMarkdown (`.Rmd`) que integra contenido estructurado con configuración LaTeX avanzada.

## 🛠️ Tecnologías

- **RMarkdown**: Documento fuente principal (`cv_latex.Rmd`)
- **LaTeX / XeLaTeX**: Motor de compilación para generar PDF de alta calidad
- **Paquetes LaTeX personalizados**:
  - `fontspec` (tipografía moderna)
  - `paracol` (diseño en 2 columnas)
  - `fontawesome5` (iconos)
  - `tikz` (tags estilo "pill")
  - `titlesec` (personalización de títulos)
  - `hyperref` (links activos)

## 📂 Estructura del Proyecto

```
.
├── cv_latex.Rmd          # Archivo fuente principal (contenido + estructura)
├── preamble.tex          # Configuración LaTeX (tema, colores, comandos personalizados)
├── cv_latex.pdf          # Currículum generado (PDF final)
├── cv_latex.tex          # Archivo LaTeX intermedio (auto-generado)
├── .github/
│   └── copilot-instructions.md  # Instrucciones para GitHub Copilot
└── README.md             # Este archivo
```

## 🚀 Compilación

Para generar el PDF desde RMarkdown:

```r
# En R o RStudio
rmarkdown::render('cv_latex.Rmd')
```

O desde la terminal:

```powershell
Rscript -e "rmarkdown::render('cv_latex.Rmd')"
```

**Requisitos previos**:
- R con el paquete `rmarkdown` instalado
- Una distribución LaTeX con XeLaTeX (TeX Live, MiKTeX, TinyTeX)
- Fuente Trebuchet MS instalada en el sistema

## 🎨 Personalización

### Cambiar colores del tema

Edita `preamble.tex` en la sección "TEMA CORPORATIVO":

```latex
\definecolor{primary}{RGB}{26, 54, 93}        % Color principal
\definecolor{accent}{RGB}{41, 82, 138}        % Color de acento
\definecolor{tagbg}{RGB}{235, 240, 248}       % Fondo de tags
```

### Ajustar espaciado y márgenes

En `cv_latex.Rmd`, modifica el bloque YAML:

```yaml
geometry:
  - top=1.8cm
  - bottom=1.8cm
  - left=1.5cm
  - right=1.5cm
```

### Cambiar la fuente principal

En `preamble.tex`:

```latex
\setmainfont{Trebuchet MS}  % Cambiar por otra fuente instalada
```

## 📋 Comandos LaTeX Personalizados

El documento incluye macros personalizadas:

- `\cvskill{Nombre}{Nivel}`: Barras de habilidad con círculos (nivel 1-5)
- `\cvevent{Título}{Fecha}{Lugar}{Institución}`: Entradas de experiencia/educación
- `\cvtag{Texto}`: Tags estilo "pill" con fondo de color

## 📧 Contacto

**Héctor Garrido Henríquez**  
📧 hectorgarridohenriquez@gmail.com  
🔗 [LinkedIn](https://www.linkedin.com/in/hectorgarridohenriquez)

---

**Licencia**: Este repositorio contiene mi CV personal. El código y la estructura pueden ser utilizados como referencia, pero el contenido es de uso privado.
