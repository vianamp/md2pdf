"""Core conversion engine: Markdown -> PDF via Pandoc + LaTeX."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from pathlib import Path
from typing import Callable

import pypandoc

logger = logging.getLogger(__name__)

# Type alias for the optional progress callback.
# Called with (phase_name: str, detail: str) at each conversion stage.
ProgressCallback = Callable[[str, str], None]


def _ensure_tinytex_on_path() -> None:
    """If pytinytex is installed, add its bin directory to PATH.

    This allows the tool to find xelatex/pdflatex even if the user
    hasn't added TinyTeX to their shell profile.
    """
    try:
        import pytinytex
        tinytex_path = pytinytex.get_tinytex_path()
        if tinytex_path and tinytex_path not in os.environ.get("PATH", ""):
            os.environ["PATH"] = tinytex_path + os.pathsep + os.environ.get("PATH", "")
            logger.debug("Added TinyTeX to PATH: %s", tinytex_path)
    except ImportError:
        pass
    except Exception as exc:
        logger.debug("Could not configure TinyTeX path: %s", exc)


# Auto-detect TinyTeX on module load
_ensure_tinytex_on_path()

# Default LaTeX template preamble for high-quality output
DEFAULT_EXTRA_ARGS = [
    "--pdf-engine=xelatex",
    "-V", "geometry:margin=1in",
    "-V", "colorlinks=true",
    "-V", "linkcolor=blue",
    "-V", "urlcolor=blue",
    "--syntax-highlighting=tango",
]


def _find_pdf_engine() -> str:
    """Detect which LaTeX engine is available on the system.

    Returns the name of the first available engine from a preference list,
    or raises a helpful error if none is found.
    """
    engines = ["xelatex", "lualatex", "pdflatex"]
    for engine in engines:
        if shutil.which(engine):
            logger.debug("Found PDF engine: %s", engine)
            return engine

    raise RuntimeError(
        "No LaTeX engine found on your system.\n"
        "Install one of the following:\n"
        "  - TinyTeX  : pip install pytinytex && python -c \"import pytinytex; pytinytex.download()\"\n"
        "  - macOS    : brew install --cask mactex-no-gui\n"
        "  - Ubuntu   : sudo apt-get install texlive-xetex texlive-fonts-recommended\n"
        "  - Windows  : https://miktex.org/download\n"
    )


# Preferred fonts in order of priority – first match wins.
_PREFERRED_MAIN_FONTS = [
    "DejaVu Serif",
    "Noto Serif",
    "Liberation Serif",
    "Times New Roman",
]
_PREFERRED_SANS_FONTS = [
    "DejaVu Sans",
    "Noto Sans",
    "Liberation Sans",
    "Arial Unicode MS",
    "Helvetica Neue",
    "Arial",
]
_PREFERRED_MONO_FONTS = [
    "DejaVu Sans Mono",
    "Noto Sans Mono",
    "Liberation Mono",
    "Menlo",
    "Courier New",
]


def _find_unicode_font(candidates: list[str]) -> str | None:
    """Return the first font from *candidates* that is installed on the system.

    Uses ``fc-list`` (fontconfig) to check availability.  Returns ``None`` if
    ``fc-list`` is not available or none of the candidates are installed.
    """
    if not shutil.which("fc-list"):
        return None
    try:
        result = subprocess.run(
            ["fc-list", "--format", "%{family[0]}\\n"],
            capture_output=True, text=True, timeout=5,
        )
        installed = {f.strip() for f in result.stdout.splitlines()}
    except Exception:
        return None

    for font in candidates:
        if font in installed:
            return font
    return None


def _unicode_font_args(engine: str) -> list[str]:
    """Return ``-V`` args that set Unicode-capable fonts for *engine*.

    Only ``xelatex`` and ``lualatex`` support ``fontspec``-based font
    selection.  For ``pdflatex`` (or when no suitable font is found) an empty
    list is returned and LaTeX will use its built-in Latin Modern family.
    """
    if engine == "pdflatex":
        return []

    args: list[str] = []
    main = _find_unicode_font(_PREFERRED_MAIN_FONTS)
    sans = _find_unicode_font(_PREFERRED_SANS_FONTS)
    mono = _find_unicode_font(_PREFERRED_MONO_FONTS)

    if main:
        args.extend(["-V", f"mainfont={main}"])
        logger.debug("Using mainfont: %s", main)
    if sans:
        args.extend(["-V", f"sansfont={sans}"])
        logger.debug("Using sansfont: %s", sans)
    if mono:
        args.extend(["-V", f"monofont={mono}"])
        logger.debug("Using monofont: %s", mono)

    return args


def _filter_v_pairs(args: list[str], predicate: str) -> list[str]:
    """Remove ``-V value`` pairs where *value* contains *predicate*.

    Pandoc ``-V`` flags come as two consecutive list items (``["-V", "key=val"]``).
    A naive list-comprehension filter on the value leaves the preceding ``-V``
    orphaned, which corrupts the argument list.  This helper removes both.
    """
    filtered: list[str] = []
    skip_next = False
    for i, arg in enumerate(args):
        if skip_next:
            skip_next = False
            continue
        if arg == "-V" and i + 1 < len(args) and predicate in args[i + 1]:
            skip_next = True          # drop this "-V" and the next value
            continue
        filtered.append(arg)
    return filtered


def _build_extra_args(
    pdf_engine: str | None = None,
    margin: str | None = None,
    toc: bool = False,
    number_sections: bool = False,
    template: str | None = None,
    extra_pandoc_args: list[str] | None = None,
) -> list[str]:
    """Build the list of extra arguments passed to Pandoc."""
    engine = pdf_engine or _find_pdf_engine()
    args = list(DEFAULT_EXTRA_ARGS)

    # Override pdf-engine
    args = [a for a in args if not a.startswith("--pdf-engine=")]
    args.insert(0, f"--pdf-engine={engine}")

    # Override margin if specified
    if margin:
        args = _filter_v_pairs(args, "geometry:margin")
        args.extend(["-V", f"geometry:margin={margin}"])

    # Set Unicode-capable fonts when using xelatex/lualatex to avoid
    # "Missing character" warnings with Latin Modern defaults.
    if engine == "pdflatex":
        logger.debug("Using pdflatex -- Unicode support may be limited")
    else:
        args.extend(_unicode_font_args(engine))

    if toc:
        args.append("--toc")

    if number_sections:
        args.append("--number-sections")

    if template:
        args.extend(["--template", template])

    if extra_pandoc_args:
        args.extend(extra_pandoc_args)

    return args


def convert(
    input_path: str | Path,
    output_path: str | Path | None = None,
    *,
    pdf_engine: str | None = None,
    margin: str | None = None,
    toc: bool = False,
    number_sections: bool = False,
    template: str | None = None,
    extra_pandoc_args: list[str] | None = None,
    progress: ProgressCallback | None = None,
) -> Path:
    """Convert a Markdown file to PDF.

    Parameters
    ----------
    input_path : str or Path
        Path to the input ``.md`` file.
    output_path : str or Path, optional
        Path for the output ``.pdf`` file.  Defaults to the same name as the
        input with a ``.pdf`` extension.
    pdf_engine : str, optional
        LaTeX engine to use (``xelatex``, ``lualatex``, ``pdflatex``).
        Auto-detected if not specified.
    margin : str, optional
        Page margin (e.g. ``"1in"``, ``"2cm"``).  Defaults to ``1in``.
    toc : bool
        Include a table of contents.
    number_sections : bool
        Number section headings.
    template : str, optional
        Path to a custom Pandoc LaTeX template.
    extra_pandoc_args : list[str], optional
        Additional raw arguments forwarded to Pandoc.
    progress : ProgressCallback, optional
        A callback invoked at each conversion phase with
        ``(phase_name, detail)`` for progress reporting.

    Returns
    -------
    Path
        The path to the generated PDF file.

    Raises
    ------
    FileNotFoundError
        If the input file does not exist.
    RuntimeError
        If no LaTeX engine is available or Pandoc conversion fails.
    """

    def _notify(phase: str, detail: str = "") -> None:
        if progress is not None:
            progress(phase, detail)

    _notify("validate", "Checking input file")
    input_path = Path(input_path).resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if not input_path.suffix.lower() in (".md", ".markdown", ".mdown", ".mkd"):
        logger.warning(
            "Input file '%s' does not have a Markdown extension. "
            "Proceeding anyway.",
            input_path.name,
        )

    if output_path is None:
        output_path = input_path.with_suffix(".pdf")
    else:
        output_path = Path(output_path).resolve()

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    _notify("configure", "Detecting engine and building options")
    extra_args = _build_extra_args(
        pdf_engine=pdf_engine,
        margin=margin,
        toc=toc,
        number_sections=number_sections,
        template=template,
        extra_pandoc_args=extra_pandoc_args,
    )

    logger.info("Converting %s -> %s", input_path.name, output_path.name)
    logger.debug("Pandoc extra args: %s", extra_args)

    _notify("convert", "Running Pandoc + LaTeX")
    try:
        pypandoc.convert_file(
            str(input_path),
            "pdf",
            outputfile=str(output_path),
            extra_args=extra_args,
        )
    except RuntimeError as exc:
        # Provide actionable error messages for common failures
        error_msg = str(exc)
        if "Missing character" in error_msg or "Unicode" in error_msg:
            raise RuntimeError(
                f"Font/encoding error during conversion. Try using xelatex or "
                f"lualatex as the PDF engine (--engine xelatex).\n"
                f"Original error: {error_msg}"
            ) from exc
        if "File" in error_msg and "not found" in error_msg:
            raise RuntimeError(
                f"A required LaTeX package is missing. If using TinyTeX, it "
                f"should auto-install. Otherwise, install the missing package "
                f"manually.\nOriginal error: {error_msg}"
            ) from exc
        raise

    _notify("finalize", "Verifying output")
    if not output_path.exists():
        raise RuntimeError(
            f"Conversion completed but output file was not created: {output_path}"
        )

    file_size = output_path.stat().st_size
    logger.info(
        "Successfully created %s (%s)",
        output_path.name,
        _human_readable_size(file_size),
    )
    _notify("done", _human_readable_size(file_size))
    return output_path


def _human_readable_size(size_bytes: int) -> str:
    """Convert bytes to a human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"
