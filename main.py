"""
S&P 500 Stock Screener — CLI Entry Point

Orchestrates the full pipeline: fetch tickers → fetch fundamentals →
soft-filter → score → rank → display.  Run with --help for usage.
"""

import argparse
import sys

from rich.console import Console

import config
import display
from fetcher import get_sp500_tickers, fetch_fundamentals, get_cache_age_hours
from filters import apply_soft_filters
from scorer import (
    compute_metric_scores,
    compute_composite_scores,
    filter_by_threshold,
    rank_by_metric,
)

console = Console()


# ─── CLI Argument Parser ──────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    """Build and return the argument parser."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="S&P 500 Stock Screener — Score and rank stocks by fundamental metrics.",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=config.DEFAULT_THRESHOLD,
        metavar="N",
        help=f"Minimum composite score to display (default: {config.DEFAULT_THRESHOLD})",
    )
    parser.add_argument(
        "--view",
        type=str,
        default="overall",
        choices=["overall", "metric", "sector", "detail"],
        metavar="MODE",
        help="View mode: overall, metric, sector, detail (default: overall)",
    )
    parser.add_argument(
        "--metric",
        type=str,
        default=None,
        metavar="NAME",
        help="Metric to rank by (for 'metric' view). Use --list-metrics to see options.",
    )
    parser.add_argument(
        "--sector",
        type=str,
        default=None,
        metavar="NAME",
        help="Sector to filter (for 'sector' view). Use --list-sectors to see options.",
    )
    parser.add_argument(
        "--symbol",
        type=str,
        default=None,
        metavar="TICKER",
        help="Stock ticker to inspect (for 'detail' view).",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=config.DEFAULT_TOP_N,
        metavar="N",
        help=f"Limit output to top N results (default: {config.DEFAULT_TOP_N})",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Output all matching stocks.",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Force re-fetch data, ignoring cache.",
    )
    parser.add_argument(
        "--export",
        type=str,
        default=None,
        metavar="PATH",
        help="Export results to CSV file.",
    )
    parser.add_argument(
        "--list-sectors",
        action="store_true",
        help="Print available GICS sector names and exit.",
    )
    parser.add_argument(
        "--list-metrics",
        action="store_true",
        help="Print available metric short-names and exit.",
    )
    return parser


# ─── View Handlers ─────────────────────────────────────────────────────────────

def _view_overall(scored, excluded, args, cache_age):
    """Default view: top stocks above the threshold."""
    filtered = filter_by_threshold(scored, args.threshold)
    display.display_overall(
        filtered, args.threshold, args.top, args.all, len(scored), len(excluded), cache_age
    )
    return filtered


def _view_metric(scored, args):
    """Rank scored stocks by a single metric (optionally filtered by sector)."""
    if not args.metric:
        console.print(
            "[bold red]Error:[/] --metric is required for 'metric' view. "
            "Use [cyan]--list-metrics[/] to see available metrics."
        )
        sys.exit(1)

    metric_key = config.resolve_metric_alias(args.metric)
    if metric_key is None:
        available = ", ".join(sorted(config.METRIC_ALIASES.keys()))
        console.print(
            f"[bold red]Error:[/] Unknown metric [yellow]{args.metric}[/]. "
            f"Available metrics: {available}"
        )
        sys.exit(1)

    sector_name = None
    if args.sector:
        target_sector = config.resolve_sector_alias(args.sector)
        sector_lookup = {
            (s.get("sector") or "").lower(): s.get("sector")
            for s in scored
            if s.get("sector")
        }
        query = target_sector.lower()
        if query not in sector_lookup:
            available = ", ".join(sorted(set(sector_lookup.values())))
            console.print(
                f"[bold red]Error:[/] Sector [yellow]{args.sector}[/] not found. "
                f"Available sectors: {available}"
            )
            sys.exit(1)
        sector_name = sector_lookup[query]
        scored = [s for s in scored if (s.get("sector") or "").lower() == query]

    metric_cfg = config.METRICS[metric_key]
    ranked = rank_by_metric(scored, metric_key)
    display.display_metric_ranking(ranked, metric_key, metric_cfg, args.top, args.all, sector_name=sector_name)
    return ranked


def _view_sector(scored, args):
    """Filter and display stocks belonging to a specific GICS sector."""
    if not args.sector:
        console.print(
            "[bold red]Error:[/] --sector is required for 'sector' view. "
            "Use [cyan]--list-sectors[/] to see available sectors."
        )
        sys.exit(1)

    if args.metric:
        return _view_metric(scored, args)

    target_sector = config.resolve_sector_alias(args.sector)

    # Case-insensitive sector matching
    sector_lookup = {
        (s.get("sector") or "").lower(): s.get("sector")
        for s in scored
        if s.get("sector")
    }
    query = target_sector.lower()
    if query not in sector_lookup:
        available = ", ".join(sorted(set(sector_lookup.values())))
        console.print(
            f"[bold red]Error:[/] Sector [yellow]{args.sector}[/] not found. "
            f"Available sectors: {available}"
        )
        sys.exit(1)

    sector_name = sector_lookup[query]
    sector_stocks = [s for s in scored if (s.get("sector") or "").lower() == query]
    display.display_sector(sector_stocks, sector_name, args.all, top_n=args.top)
    return sector_stocks


def _view_detail(scored, args):
    """Show a detailed breakdown for a single stock."""
    if not args.symbol:
        console.print(
            "[bold red]Error:[/] --symbol is required for 'detail' view."
        )
        sys.exit(1)

    symbol_upper = args.symbol.upper()
    stock = next(
        (s for s in scored if (s.get("symbol") or "").upper() == symbol_upper), None
    )
    if stock is None:
        # Suggest close matches
        all_symbols = sorted((s.get("symbol") or "") for s in scored if s.get("symbol"))
        console.print(
            f"[bold red]Error:[/] Symbol [yellow]{symbol_upper}[/] not found in scored data. "
            f"Available symbols ({len(all_symbols)} total) include: "
            f"{', '.join(all_symbols[:10])}…"
        )
        sys.exit(1)

    display.display_detail(stock, total_scored=len(scored))
    return [stock]


# ─── Main Pipeline ─────────────────────────────────────────────────────────────

def main():
    """Run the S&P 500 Stock Screener pipeline."""
    parser = build_parser()
    args = parser.parse_args()

    # ── Quick-exit informational commands ──────────────────────────────────
    if args.list_metrics:
        display.display_metrics_list()
        sys.exit(0)

    # ── Fetch tickers ─────────────────────────────────────────────────────
    console.print("[bold cyan]Fetching S&P 500 ticker list…[/]")
    tickers_info = get_sp500_tickers()
    console.print(f"  Found [green]{len(tickers_info)}[/] tickers.")

    if args.list_sectors:
        sectors = sorted({t.get("sector", "Unknown") for t in tickers_info})
        sector_dicts = [{"sector": s} for s in sectors]
        display.display_sectors_list(sector_dicts)
        sys.exit(0)

    # ── Fetch fundamentals ────────────────────────────────────────────────
    console.print("[bold cyan]Fetching data…[/]")
    stocks_data = fetch_fundamentals(tickers_info, force_refresh=args.refresh)
    console.print(f"  Received data for [green]{len(stocks_data)}[/] stocks.")

    # ── Soft pre-filters ──────────────────────────────────────────────────
    passed, excluded = apply_soft_filters(stocks_data)
    display.display_excluded_summary(excluded)

    # ── Score ─────────────────────────────────────────────────────────────
    console.print("[bold cyan]Computing scores…[/]")
    scored = compute_metric_scores(passed)
    scored = compute_composite_scores(scored)

    # ── Cache age ─────────────────────────────────────────────────────────
    cache_age = get_cache_age_hours()

    # ── Route to the requested view ───────────────────────────────────────
    # Auto-detect view mode if default 'overall' was kept but specific arguments were given
    if args.view == "overall":
        if args.symbol:
            args.view = "detail"
        elif args.metric:
            args.view = "metric"
        elif args.sector:
            args.view = "sector"

    view_handlers = {
        "overall": lambda: _view_overall(scored, excluded, args, cache_age),
        "metric": lambda: _view_metric(scored, args),
        "sector": lambda: _view_sector(scored, args),
        "detail": lambda: _view_detail(scored, args),
    }
    result_data = view_handlers[args.view]()

    # ── Optional CSV export ───────────────────────────────────────────────
    if args.export:
        display.export_to_csv(result_data, args.export)
        console.print(f"[green]✓[/] Results exported to [bold]{args.export}[/]")


# ─── Entry Point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Interrupted.[/] Exiting gracefully.")
        sys.exit(130)
