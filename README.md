# md2pdf

A CLI tool that converts Markdown files to high-quality PDFs with native LaTeX math support.

## Features

- **Publication-quality math** -- Native LaTeX rendering of `$...$` (inline) and `$$...$$` (display) math expressions
- **Auto-detection** -- Finds `xelatex` / `lualatex` / `pdflatex` automatically; auto-adds TinyTeX to `PATH` if installed via `pytinytex`
- **Unicode-aware fonts** -- Automatically selects Unicode-capable system fonts to avoid missing-character warnings
- **Rich CLI output** -- Animated progress spinner, styled success/error panels, and elapsed time display
- **Syntax highlighting** -- Code blocks rendered with the Tango color scheme
- **Flexible options** -- Output path, engine selection, margins, table of contents, numbered sections, custom templates, and raw Pandoc arguments
- **Actionable errors** -- Clear messages with install instructions when dependencies are missing

## Installation

### 1. Install md2pdf

```bash
pip install .
```

Or in development mode:

```bash
pip install -e .
```

### 2. Install a LaTeX engine

A LaTeX engine is required for PDF generation. Choose one of the following:

**Option A: TinyTeX (recommended, lightweight)**

```bash
pip install pytinytex
python -c "import pytinytex; pytinytex.download_tinytex()"
```

`md2pdf` will automatically detect and use TinyTeX -- no `PATH` configuration needed.

**Option B: System LaTeX distribution**

| Platform | Command |
|----------|---------|
| macOS    | `brew install --cask mactex-no-gui` |
| Ubuntu/Debian | `sudo apt-get install texlive-xetex texlive-fonts-recommended` |
| Fedora   | `sudo dnf install texlive-xetex texlive-collection-fontsrecommended` |
| Windows  | Install [MiKTeX](https://miktex.org/download) |

## Usage

### Basic conversion

```bash
md2pdf document.md
```

This creates `document.pdf` in the same directory.

### Custom output path

```bash
md2pdf document.md -o output.pdf
```

### Table of contents and numbered sections

```bash
md2pdf document.md --toc --number-sections
```

### Custom margins

```bash
md2pdf document.md --margin 2cm
```

### Select a specific LaTeX engine

```bash
md2pdf document.md --engine lualatex
```

### Pass additional Pandoc arguments

```bash
md2pdf document.md --pandoc-arg="--listings" --pandoc-arg="--shift-heading-level-by=-1"
```

### Verbose output for debugging

```bash
md2pdf document.md -v
```

### Quiet mode (errors only)

```bash
md2pdf document.md -q
```

## CLI Reference

```
Usage: md2pdf [OPTIONS] INPUT_FILE

Options:
  -o, --output FILE               Output PDF file path (default: <input>.pdf)
  --engine [xelatex|lualatex|pdflatex]
                                  LaTeX engine (auto-detected if omitted)
  --margin TEXT                   Page margin, e.g. "1in", "2cm" (default: 1in)
  --toc                           Include a table of contents
  -N, --number-sections           Number section headings
  --template FILE                 Custom Pandoc LaTeX template
  --pandoc-arg TEXT               Extra Pandoc arguments (repeatable)
  -v, --verbose                   Debug logging
  -q, --quiet                     Suppress all output except errors
  --version                       Show version and exit
  -h, --help                      Show help and exit
```

## Requirements

- Python 3.10+
- A LaTeX engine (`xelatex`, `lualatex`, or `pdflatex`)

Python dependencies are installed automatically:

- [click](https://click.palletsprojects.com/) -- CLI framework
- [pypandoc-binary](https://github.com/JessicaTegworksner/pypandoc) -- Pandoc bindings (bundles Pandoc)
- [rich](https://rich.readthedocs.io/) -- Terminal formatting and progress display

## License

MIT
