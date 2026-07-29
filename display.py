import csv
import math
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box
import config

console = Console()

def _score_color(score: float) -> str:
    if score >= 80:
        return "bold green"
    if score >= 70:
        return "green"
    if score >= 50:
        return "yellow"
    if score >= 30:
        return "red"
    return "bold red"

def _format_value(value, fmt: str) -> str:
    if value is None:
        return "—"
    if fmt in ("3sf", "3sf%"):
        try:
            val = float(value)
        except (ValueError, TypeError):
            return "—"

        if math.isnan(val) or math.isinf(val):
            return "—"

        is_percentage = (fmt == "3sf%")
        if is_percentage:
            val = val * 100

        if val == 0:
            res = "0.00"
        else:
            abs_val = abs(val)
            digits_before_dec = int(math.floor(math.log10(abs_val))) + 1
            decimals = 3 - digits_before_dec
            if decimals > 0:
                res = f"{val:.{decimals}f}"
            else:
                rounded = round(val, decimals)
                res = f"{int(rounded)}" if rounded == int(rounded) else f"{rounded:.0f}"

        if is_percentage:
            res += "%"
        return res

    try:
        # If it's a number, format it
        return f"{value:{fmt}}"
    except Exception:
        return "—"

def _get_raw_value(stock: dict, metric_name: str, metric_cfg: dict):
    if metric_cfg.get("computed"):
        return stock.get(metric_name)
    return stock.get(metric_cfg["key"])

def display_overall(stocks: list[dict], threshold: float, top_n: int, all: bool, total_scored: int, total_excluded: int, cache_age_hours: float = None):
    subtitle_parts = [
        f"Threshold: {threshold}",
        f"Scored: {total_scored}",
        f"Above: {len(stocks)}",
        f"Excluded: {total_excluded}"
    ]
    if cache_age_hours is not None:
        subtitle_parts.append(f"Data: {cache_age_hours:.1f} hours ago")
        
    panel = Panel(
        " | ".join(subtitle_parts),
        title="S&P 500 Stock Screener",
        border_style="cyan"
    )
    console.print(panel)
    
    table = Table(box=box.ROUNDED)
    table.add_column("Rank", justify="right", no_wrap=True, min_width=4)
    table.add_column("Symbol", style="bold cyan", no_wrap=True, min_width=6)
    table.add_column("Sector", no_wrap=True, min_width=12)
    
    for metric_name, cfg in config.METRICS.items():
        table.add_column(cfg["display_name"], justify="right", no_wrap=True, min_width=6)
        
    table.add_column("Score", justify="right", no_wrap=True, min_width=6)
    
    if all:
        top_n = len(stocks)

    for stock in stocks[:top_n]:
        rank = str(stock.get("composite_rank_overall", ""))
        symbol = stock.get("symbol", "")
        sector = stock.get("sector", "")
        
        row = [rank, symbol, sector]
        
        for metric_name, cfg in config.METRICS.items():
            val = _get_raw_value(stock, metric_name, cfg)
            row.append(_format_value(val, cfg["format"]))
            
        score = stock.get("composite_score", 0)
        score_str = f"[{_score_color(score)}]{score:.1f}[/]"
        row.append(score_str)
        
        table.add_row(*row)
        
    console.print(table)


def display_metric_ranking(stocks: list[dict], metric_name: str, metric_cfg: dict, top_n: int, all: bool, sector_name: str = None):
    display_name = metric_cfg["display_name"]
    direction = f"Note: Lower {display_name} is better" if metric_cfg.get("lower_is_better") else f"Note: Higher {display_name} is better"
    
    title_str = f"Ranking by: {display_name}"
    if sector_name:
        title_str += f" (Sector: {sector_name})"

    panel = Panel(
        direction,
        title=title_str,
        border_style="cyan"
    )
    console.print(panel)

    if all:
        top_n = len(stocks)
    
    table = Table(box=box.ROUNDED)
    table.add_column("Rank", justify="right", no_wrap=True, min_width=4)
    table.add_column("Symbol", style="bold cyan", no_wrap=True, min_width=6)
    table.add_column("Sector", no_wrap=True, min_width=15)
    table.add_column(f"{display_name} Value", justify="right", no_wrap=True, min_width=10)
    table.add_column(f"{display_name} Score", justify="right", no_wrap=True, min_width=10)
    table.add_column("Overall Score", justify="right", no_wrap=True, min_width=10)
    
    for i, stock in enumerate(stocks[:top_n]):
        rank = str(i + 1)
        symbol = stock.get("symbol", "")
        sector = stock.get("sector", "")
        
        val = _get_raw_value(stock, metric_name, metric_cfg)
        val_str = _format_value(val, metric_cfg["format"])
        
        metric_score = stock.get(f"{metric_name}_score")
        if metric_score is not None:
            metric_score_str = f"[{_score_color(metric_score)}]{metric_score:.1f}[/]"
        else:
            metric_score_str = "—"
        
        overall_score = stock.get("composite_score", 0)
        overall_score_str = f"[{_score_color(overall_score)}]{overall_score:.1f}[/]"
        
        table.add_row(rank, symbol, sector, val_str, metric_score_str, overall_score_str)
        
    console.print(table)


def display_sector(stocks: list[dict], sector_name: str, all: bool, top_n: int = None):
    sector_stocks = [s for s in stocks if (s.get("sector") or "").lower() == sector_name.lower()]
    sector_stocks.sort(key=lambda s: (s.get("composite_score") or 0), reverse=True)
    total_in_sector = len(sector_stocks)
    
    if all:
        top_n = len(sector_stocks)

    if top_n is not None and top_n > 0:
        sector_stocks = sector_stocks[:top_n]
    
    subtitle = f"Total Stocks: {total_in_sector}"
    if top_n is not None and top_n > 0 and top_n < total_in_sector:
        subtitle += f" (showing top {len(sector_stocks)})"
    panel = Panel(
        subtitle,
        title=f"Sector: {sector_name}",
        border_style="cyan"
    )
    console.print(panel)
    
    table = Table(box=box.ROUNDED)
    table.add_column("Rank", justify="right", no_wrap=True, min_width=4)
    table.add_column("Symbol", style="bold cyan", no_wrap=True, min_width=6)
    
    for metric_name, cfg in config.METRICS.items():
        table.add_column(cfg["display_name"], justify="right", no_wrap=True, min_width=6)
        
    table.add_column("Score", justify="right", no_wrap=True, min_width=6)
    
    for i, stock in enumerate(sector_stocks):
        rank = str(i + 1)
        symbol = stock.get("symbol", "")
            
        row = [rank, symbol]
        for metric_name, cfg in config.METRICS.items():
            val = _get_raw_value(stock, metric_name, cfg)
            row.append(_format_value(val, cfg["format"]))
            
        score = stock.get("composite_score", 0)
        score_str = f"[{_score_color(score)}]{score:.1f}[/]"
        row.append(score_str)
        table.add_row(*row)
        
    console.print(table)


def display_detail(stock: dict, total_scored: int = None):
    symbol = stock.get("symbol", "")
    company = stock.get("name", "")
    sector = stock.get("sector", "")
    score = stock.get("composite_score", 0)
    
    title_str = f"Symbol: {symbol} | Overall Score: "
    if score is not None:
        title_str += f"[{_score_color(score)}]{score:.1f}[/]"
    else:
        title_str += "—"
        
    panel = Panel(
        f"Company: {company} | Sector: {sector}",
        title=title_str,
        border_style="cyan"
    )
    console.print(panel)
    
    table = Table(box=box.ROUNDED)
    table.add_column("Metric", style="bold", no_wrap=True, min_width=15)
    table.add_column("Raw Value", justify="right", no_wrap=True, min_width=10)
    table.add_column("Sector Avg", justify="right", no_wrap=True, min_width=10)
    table.add_column("Sector Rank", justify="right", no_wrap=True, min_width=12)
    table.add_column("Score (0-100)", justify="right", no_wrap=True, min_width=12)
    table.add_column("Weight", justify="right", no_wrap=True, min_width=8)
    
    for metric_name, cfg in config.METRICS.items():
        m_score = stock.get(f"{metric_name}_score")
        if m_score is None:
            val_str = "—"
            avg_str = "—"
            rank_str = "—"
            score_str = "—"
            weight_str = f"{cfg['weight']:.0%}"
            style = "dim"
        else:
            val = _get_raw_value(stock, metric_name, cfg)
            val_str = _format_value(val, cfg["format"])
            
            avg = stock.get(f"{metric_name}_sector_avg")
            avg_str = _format_value(avg, cfg["format"])
            
            m_rank = stock.get(f"{metric_name}_sector_rank")
            m_count = stock.get(f"{metric_name}_sector_count")
            rank_str = f"{m_rank} / {m_count}" if m_rank and m_count else "—"
            
            score_str = f"[{_score_color(m_score)}]{m_score:.1f}[/]"
            weight_str = f"{cfg['weight']:.0%}"
            style = None
            
        table.add_row(
            cfg["display_name"],
            val_str,
            avg_str,
            rank_str,
            score_str,
            weight_str,
            style=style
        )
        
    console.print(table)
    
    c_rank_sector = stock.get("composite_rank_sector", "—")
    sector_total = stock.get("sector_total", "—")
    c_rank_overall = stock.get("composite_rank_overall", "—")
    total_str = str(total_scored) if total_scored else "—"
    
    console.print(f"[dim]Composite rank in sector: {c_rank_sector} / {sector_total}  |  Composite rank in S&P 500: {c_rank_overall} / {total_str}[/dim]")


def display_excluded_summary(excluded: list[dict]):
    reasons = {}
    for ex in excluded:
        r = ex.get("excluded_reason", "Unknown")
        reasons[r] = reasons.get(r, 0) + 1
        
    if not reasons:
        console.print("[dim]No stocks excluded.[/dim]")
        return
        
    console.print("[dim]Excluded Stocks Summary:[/dim]")
    for r, count in reasons.items():
        console.print(f"[dim]- {r}: {count}[/dim]")


def display_sectors_list(stocks: list[dict]):
    sectors = sorted(list(set(s.get("sector") for s in stocks if s.get("sector"))))
    console.print(Panel("[bold cyan]Available Sectors[/]", border_style="cyan"))
    for i, s in enumerate(sectors):
        console.print(f"{i + 1}. {s}")


def display_metrics_list():
    console.print(Panel("[bold cyan]Available Metrics[/]", border_style="cyan"))
    table = Table(box=box.ROUNDED)
    table.add_column("Metric", style="bold", no_wrap=True, min_width=12)
    table.add_column("CLI Aliases", no_wrap=True, min_width=20)
    table.add_column("Direction", no_wrap=True, min_width=18)
    table.add_column("Weight", justify="right", no_wrap=True, min_width=8)
    
    # Group aliases by metric name to avoid duplicate rows
    aliases_by_metric = {}
    for alias, metric_name in config.METRIC_ALIASES.items():
        if metric_name not in aliases_by_metric:
            aliases_by_metric[metric_name] = []
        aliases_by_metric[metric_name].append(alias)
    
    for metric_name, cfg in config.METRICS.items():
        direction = "↓ Lower is better" if cfg.get("lower_is_better") else "↑ Higher is better"
        aliases = aliases_by_metric.get(metric_name, [metric_name])
        # Filter out aliases that are just the metric name itself
        short_aliases = [a for a in aliases if a != metric_name]
        alias_str = ", ".join(short_aliases) if short_aliases else metric_name
        table.add_row(cfg["display_name"], alias_str, direction, f"{cfg['weight']:.0%}")
            
    console.print(table)


def export_to_csv(stocks: list[dict], filepath: str):
    if not stocks:
        console.print("[yellow]No stocks to export.[/yellow]")
        return
        
    headers = ["symbol", "name", "sector", "composite_score"]
    
    for metric_name in config.METRICS:
        headers.append(f"{metric_name}_raw")
        headers.append(f"{metric_name}_score")
        
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers, extrasaction='ignore')
        writer.writeheader()
        
        for stock in stocks:
            row = {
                "symbol": stock.get("symbol"),
                "name": stock.get("name"),
                "sector": stock.get("sector"),
                "composite_score": stock.get("composite_score")
            }
            for metric_name, cfg in config.METRICS.items():
                row[f"{metric_name}_raw"] = _get_raw_value(stock, metric_name, cfg)
                row[f"{metric_name}_score"] = stock.get(f"{metric_name}_score")
                
            writer.writerow(row)
            
    console.print(f"[bold green]Data exported successfully to: {filepath}[/bold green]")
