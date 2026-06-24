"""CLI entry point for Resume Story."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, TextColumn

from . import __version__
from .resume_parser import parse_resume, Resume
from .story_generator import generate_story, Story
from .visualizer import render_html, save_html

app = typer.Typer(
    name="resume-story",
    help="Convert your resume into a narrative career story with beautiful visualizations.",
    add_completion=False,
)

console = Console()


def _setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(level=level, format="%(levelname)s: %(message)s")


# ---------------------------------------------------------------------------
# parse command
# ---------------------------------------------------------------------------

@app.command()
def parse(
    file: Path = typer.Argument(..., help="Path to the resume file.", exists=True, readable=True),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output JSON file path."),
    llm: bool = typer.Option(False, "--llm", help="Use LLM normalization for unstructured formats."),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="LLM model name."),
    api_key: Optional[str] = typer.Option(None, "--api-key", help="LLM API Key (or set LLM_API_KEY)."),
    api_url: Optional[str] = typer.Option(None, "--api-url", help="LLM API URL (or set LLM_API_URL)."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging."),
) -> None:
    """Parse a resume file and display structured data."""
    _setup_logging(verbose)

    with Progress(
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Parsing resume...", total=None)
        try:
            resume = parse_resume(
                file,
                use_llm=llm,
                model=model,
                api_key=api_key,
                api_url=api_url,
            )
        except Exception as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(code=1)
        progress.update(task, description="Done!")

    # Display result
    json_str = resume.to_json()
    panel = Panel(json_str, title=f"[bold]{resume.name}[/bold] - {resume.title}", border_style="cyan")
    console.print(panel)

    # Save to file if requested
    if output:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json_str, encoding="utf-8")
        console.print(f"[green]Saved to:[/green] {output}")


# ---------------------------------------------------------------------------
# story command
# ---------------------------------------------------------------------------

@app.command()
def story(
    file: Path = typer.Argument(..., help="Path to the resume file.", exists=True, readable=True),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output HTML file path."),
    style: str = typer.Option("story", "--style", "-s", help="Template style: story, dashboard, immersive3d, minimal, bento, retro."),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="LLM model name."),
    api_key: Optional[str] = typer.Option(None, "--api-key", help="LLM API Key (or set LLM_API_KEY)."),
    api_url: Optional[str] = typer.Option(None, "--api-url", help="LLM API URL (or set LLM_API_URL)."),
    open_browser: bool = typer.Option(False, "--open", "-O", help="Open in browser after generation."),
    no_llm: bool = typer.Option(False, "--no-llm", help="Skip all LLM calls, use heuristic parsing + fallback story."),
    normalize: bool = typer.Option(False, "--normalize", help="Use LLM normalization only, story uses fallback."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging."),
) -> None:
    """Generate a narrative career story and render it as HTML."""
    _setup_logging(verbose)

    # Determine LLM usage
    use_llm_parse = not no_llm and (llm_requested(file) or normalize)
    use_llm_story = not no_llm and not normalize

    # Default output path
    if output is None:
        stem = file.stem
        output = Path(f"{stem}_story.html")

    with Progress(
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Step 1: Parse resume
        task1 = progress.add_task("[cyan]Parsing resume...", total=None)
        try:
            resume = parse_resume(
                file,
                use_llm=use_llm_parse,
                model=model,
                api_key=api_key,
                api_url=api_url,
            )
        except Exception as e:
            console.print(f"[red]Error parsing resume:[/red] {e}")
            raise typer.Exit(code=1)
        progress.update(task1, description="[green]Resume parsed!")

        # Step 2: Generate story
        task2 = progress.add_task("[cyan]Generating story...", total=None)
        try:
            story_data = generate_story(
                resume,
                use_llm=use_llm_story,
                model=model,
                api_key=api_key,
                api_url=api_url,
            )
        except Exception as e:
            console.print(f"[red]Error generating story:[/red] {e}")
            raise typer.Exit(code=1)
        progress.update(task2, description="[green]Story generated!")

        # Step 3: Render HTML
        task3 = progress.add_task("[cyan]Rendering HTML...", total=None)
        try:
            html = render_html(story_data, resume, style=style)
        except Exception as e:
            console.print(f"[red]Error rendering HTML:[/red] {e}")
            raise typer.Exit(code=1)
        progress.update(task3, description="[green]HTML rendered!")

    # Step 4: Save HTML
    try:
        saved_path = save_html(html, output, open_browser=open_browser)
    except Exception as e:
        console.print(f"[red]Error saving HTML:[/red] {e}")
        raise typer.Exit(code=1)

    console.print(Panel(
        f"[bold green]Story generated successfully![/bold green]\n\n"
        f"  Style: [cyan]{style}[/cyan]\n"
        f"  Output: [cyan]{saved_path}[/cyan]\n"
        f"  Hero: [bold]{story_data.hero_name}[/bold] - {story_data.hero_title}\n"
        f"  Theme: {story_data.theme}",
        title="Resume Story",
        border_style="green",
    ))


def llm_requested(file: Path) -> bool:
    """Check if the file is an unstructured format that would benefit from LLM."""
    return file.suffix.lower() in (".pdf", ".md", ".txt")


# ---------------------------------------------------------------------------
# version command
# ---------------------------------------------------------------------------

@app.command()
def version() -> None:
    """Show version information."""
    console.print(f"[bold]Resume Story[/bold] v{__version__}")


# ---------------------------------------------------------------------------
# init command
# ---------------------------------------------------------------------------

_EXAMPLE_YAML = Path(__file__).parent / "examples" / "resume_example.yaml"


@app.command()
def init(
    output: Optional[Path] = typer.Option(
        None, "--output", "-o",
        help="Output file path (default: resume.yaml in current directory).",
    ),
    force: bool = typer.Option(
        False, "--force", "-f",
        help="Overwrite the file if it already exists.",
    ),
) -> None:
    """Create a resume template file for you to edit.

    Copies the example YAML into your current directory so you can
    fill in your own information.  After editing, run:

        resume-story story resume.yaml --no-llm --open
    """
    dest = output if output is not None else Path("resume.yaml")
    dest = Path(dest)

    if dest.exists() and not force:
        console.print(
            f"[yellow]File already exists:[/yellow] {dest}\n"
            f"Use [cyan]--force[/cyan] to overwrite, or choose a different name with [cyan]-o[/cyan]."
        )
        raise typer.Exit(code=1)

    if not _EXAMPLE_YAML.exists():
        console.print("[red]Error:[/red] Bundled example file not found. The package may be corrupted.")
        raise typer.Exit(code=1)

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(_EXAMPLE_YAML.read_text(encoding="utf-8"), encoding="utf-8")

    console.print(
        f"[green]Resume template created:[/green] [bold]{dest}[/bold]\n\n"
        f"  [dim]1. Edit [bold]{dest}[/bold] with your own information[/dim]\n"
        f"  [dim]2. Generate your story:[/dim]\n\n"
        f"     [cyan]resume-story story {dest} --no-llm --open[/cyan]\n"
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app()
