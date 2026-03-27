"""Command-line interface for md2pdf."""

from __future__ import annotations

import logging
import sys
import threading
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.text import Text
from rich.theme import Theme

from md2pdf import __version__
from md2pdf.converter import convert

# Custom theme for consistent styling
_THEME = Theme({
    "info": "cyan",
    "success": "bold green",
    "warning": "bold yellow",
    "error": "bold red",
    "filename": "bold magenta",
    "detail": "dim",
    "phase": "bold cyan",
})

console = Console(theme=_THEME, stderr=True)

# Ordered conversion phases with human-readable labels.
_PHASE_LABELS = {
    "validate":  "Validating input",
    "configure": "Configuring engine & fonts",
    "convert":   "Running Pandoc + LaTeX",
    "finalize":  "Verifying output",
    "done":      "Done",
}


def _run_conversion_with_progress(
    quiet: bool,
    **convert_kwargs: object,
) -> Path:
    """Run :func:`convert` inside a Rich status display.

    Uses a spinner with phase labels rather than a percentage bar, since
    ``pypandoc.convert_file`` is an opaque blocking call that provides
    no intermediate progress.  Each conversion phase updates the spinner
    text so the user sees what is happening.
    """
    result_box: list[Path] = []
    error_box: list[BaseException] = []
    phase_lock = threading.Lock()
    phase_name: list[str] = ["validate"]
    finished = threading.Event()

    def _on_phase(phase: str, _detail: str) -> None:
        with phase_lock:
            phase_name[0] = phase
        if phase == "done":
            finished.set()

    def _convert_thread() -> None:
        try:
            result = convert(**convert_kwargs, progress=_on_phase)  # type: ignore[arg-type]
            result_box.append(result)
        except BaseException as exc:
            error_box.append(exc)
        finally:
            finished.set()

    if quiet:
        # In quiet mode, skip the progress display entirely.
        try:
            return convert(**convert_kwargs)  # type: ignore[arg-type]
        except BaseException:
            raise

    with Progress(
        SpinnerColumn("dots"),
        TextColumn("{task.fields[status]}"),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Converting", total=None, status="Starting...")

        thread = threading.Thread(target=_convert_thread, daemon=True)
        thread.start()

        while not finished.is_set():
            with phase_lock:
                name = phase_name[0]
            label = _PHASE_LABELS.get(name, name)
            progress.update(task, status=f"[phase]{label}[/phase]")
            finished.wait(timeout=0.1)

        thread.join()

    # After the spinner clears, print a summary of completed steps.
    for key in ("validate", "configure", "convert", "finalize"):
        console.print(Text.assemble(
            ("  [done] ", "success"),
            (_PHASE_LABELS[key], ""),
        ))
    console.print()

    if error_box:
        raise error_box[0]
    return result_box[0]


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("input_file", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "-o", "--output",
    type=click.Path(dir_okay=False),
    default=None,
    help="Output PDF file path. Defaults to <input>.pdf.",
)
@click.option(
    "--engine",
    type=click.Choice(["xelatex", "lualatex", "pdflatex"], case_sensitive=False),
    default=None,
    help="LaTeX engine to use. Auto-detected if not specified.",
)
@click.option(
    "--margin",
    type=str,
    default=None,
    help='Page margin (e.g. "1in", "2cm", "0.75in"). Default: 1in.',
)
@click.option(
    "--toc",
    is_flag=True,
    default=False,
    help="Include a table of contents.",
)
@click.option(
    "--number-sections", "-N",
    is_flag=True,
    default=False,
    help="Number section headings.",
)
@click.option(
    "--template",
    type=click.Path(exists=True, dir_okay=False),
    default=None,
    help="Path to a custom Pandoc LaTeX template.",
)
@click.option(
    "--pandoc-arg",
    multiple=True,
    help="Additional arguments passed directly to Pandoc. Can be repeated.",
)
@click.option(
    "-v", "--verbose",
    is_flag=True,
    default=False,
    help="Enable verbose (debug) logging.",
)
@click.option(
    "-q", "--quiet",
    is_flag=True,
    default=False,
    help="Suppress all output except errors.",
)
@click.version_option(version=__version__, prog_name="md2pdf")
def main(
    input_file: str,
    output: str | None,
    engine: str | None,
    margin: str | None,
    toc: bool,
    number_sections: bool,
    template: str | None,
    pandoc_arg: tuple[str, ...],
    verbose: bool,
    quiet: bool,
) -> None:
    """Convert a Markdown file to a high-quality PDF.

    Supports LaTeX math equations ($...$ for inline, $$...$$ for display),
    code highlighting, tables, images, and more.

    \b
    Examples:
        md2pdf document.md
        md2pdf document.md -o output.pdf
        md2pdf document.md --toc --number-sections
        md2pdf document.md --margin 2cm --engine lualatex
        md2pdf document.md --pandoc-arg="--listings"
    """
    # Configure logging — only used in verbose mode; Rich handles normal output.
    if verbose:
        logging.basicConfig(
            level=logging.DEBUG,
            format="%(message)s",
            handlers=[logging.StreamHandler(sys.stderr)],
        )
    elif not quiet:
        logging.basicConfig(
            level=logging.WARNING,
            format="%(message)s",
            handlers=[logging.StreamHandler(sys.stderr)],
        )
    else:
        logging.basicConfig(
            level=logging.ERROR,
            format="%(message)s",
            handlers=[logging.StreamHandler(sys.stderr)],
        )

    input_name = Path(input_file).name

    if not quiet:
        console.print()
        header = Text.assemble(
            ("md2pdf", "bold cyan"),
            ("  ", ""),
            (f"v{__version__}", "dim"),
        )
        console.print(header)
        console.print(
            Text.assemble(("Input  ", "bold"), (input_name, "filename")),
        )
        if output:
            console.print(
                Text.assemble(("Output ", "bold"), (output, "filename")),
            )
        console.print()

    try:
        result = _run_conversion_with_progress(
            quiet=quiet,
            input_path=input_file,
            output_path=output,
            pdf_engine=engine,
            margin=margin,
            toc=toc,
            number_sections=number_sections,
            template=template,
            extra_pandoc_args=list(pandoc_arg) if pandoc_arg else None,
        )

        if not quiet:
            file_size = result.stat().st_size
            size_str = _human_readable_size(file_size)

            panel = Panel.fit(
                Text.assemble(
                    ("Created ", "success"),
                    (str(result), "filename"),
                    ("\n", ""),
                    ("Size    ", "bold"),
                    (size_str, "info"),
                ),
                border_style="green",
                title="[bold green]Success",
                title_align="left",
            )
            console.print(panel)
            console.print()

    except FileNotFoundError as exc:
        _print_error(str(exc))
        raise SystemExit(1) from exc
    except RuntimeError as exc:
        _print_error(str(exc))
        raise SystemExit(1) from exc
    except Exception as exc:
        _print_error(f"Unexpected error: {exc}")
        if verbose:
            console.print_exception()
        raise SystemExit(1) from exc


def _print_error(message: str) -> None:
    """Display a styled error panel."""
    console.print()
    panel = Panel.fit(
        Text(message, style="error"),
        border_style="red",
        title="[bold red]Error",
        title_align="left",
    )
    console.print(panel)
    console.print()


def _human_readable_size(size_bytes: int) -> str:
    """Convert bytes to a human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


if __name__ == "__main__":
    main()
