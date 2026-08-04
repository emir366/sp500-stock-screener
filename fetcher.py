"""
S&P 500 Stock Screener — Fetcher

Handles fetching the S&P 500 ticker list from Wikipedia,
downloading fundamental data from yfinance, and caching the results.
"""

import os
import json
import time
from datetime import datetime, timezone
import pandas as pd
import yfinance as yf
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn
from rich.console import Console

import config

console = Console()

def get_sp500_tickers() -> list[dict]:
    """
    Scrapes the list of S&P 500 companies from Wikipedia.
    Returns a list of dictionaries with symbol, name, and sector.
    """
    import requests as req
    from io import StringIO

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }
        resp = req.get(config.WIKIPEDIA_SP500_URL, headers=headers)
        resp.raise_for_status()
        tables = pd.read_html(StringIO(resp.text))
        df = tables[0]
        
        tickers_info = []
        for _, row in df.iterrows():
            symbol = str(row["Symbol"]).replace(".", "-")
            name = str(row["Security"])
            sector = str(row["GICS Sector"])
            
            tickers_info.append({
                "symbol": symbol,
                "name": name,
                "sector": sector
            })
            
        return tickers_info
    except Exception as e:
        console.print(f"[bold red]Error fetching S&P 500 tickers:[/bold red] {e}")
        return []

def get_cache_age_hours() -> float | None:
    """
    Returns the age of the cache in hours, or None if no cache exists or is invalid.
    """
    if not os.path.exists(config.CACHE_FILE_PATH):
        return None
        
    try:
        with open(config.CACHE_FILE_PATH, "r") as f:
            data = json.load(f)
            
        fetched_at_str = data.get("fetched_at")
        if not fetched_at_str:
            return None
            
        fetched_at = datetime.fromisoformat(fetched_at_str)
        now = datetime.now(timezone.utc)
        age = (now - fetched_at).total_seconds() / 3600.0
        return age
    except Exception:
        return None

def fetch_fundamentals(tickers_info: list[dict], force_refresh: bool = False) -> list[dict]:
    """
    Fetches fundamental data for a list of tickers, using a local cache if available and fresh.
    """
    # Check cache first
    if not force_refresh:
        age_hours = get_cache_age_hours()
        if age_hours is not None and age_hours < config.CACHE_MAX_AGE_HOURS:
            console.print(f"[dim]Using cached data (age: {age_hours:.1f} hours).[/dim]")
            try:
                with open(config.CACHE_FILE_PATH, "r") as f:
                    cache = json.load(f)
                return cache.get("data", [])
            except Exception as e:
                console.print(f"[bold red]Error reading cache:[/bold red] {e}")
                
    console.print("[bold blue]Fetching fresh data...[/bold blue]")
    
    keys_to_fetch = config.get_all_fetch_keys()
    results = []
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeRemainingColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Downloading...", total=len(tickers_info))
        
        for i in range(0, len(tickers_info), config.BATCH_SIZE):
            batch = tickers_info[i:i + config.BATCH_SIZE]
            
            for ticker_dict in batch:
                symbol = ticker_dict["symbol"]
                
                try:
                    ticker = yf.Ticker(symbol)
                    info = ticker.info
                    
                    data_dict = {
                        "symbol": symbol,
                        "name": ticker_dict["name"],
                        "sector": ticker_dict["sector"]
                    }
                    
                    for key in keys_to_fetch:
                        data_dict[key] = info.get(key, None)
                        
                    if not data_dict["sector"]:
                        data_dict["sector"] = ticker_dict.get("sector")
                    
                    # Convert Debt to Equity percentage to ratio
                    if data_dict["debtToEquity"] is not None:
                        data_dict["debtToEquity"] /= 100
                    
                    # Compute FCF Yield
                    fcf = data_dict["freeCashflow"]
                    mcap = data_dict["marketCap"]
                    
                    if fcf is not None and mcap is not None and mcap > 0:
                        data_dict["fcf_yield"] = fcf / mcap
                    else:
                        data_dict["fcf_yield"] = None
                        
                    results.append(data_dict)
                    
                except Exception as e:
                    progress.console.print(f"[bold yellow]Warning:[/bold yellow] Failed to fetch {symbol}: {e}")
                    
                progress.advance(task)
                
            if i + config.BATCH_SIZE < len(tickers_info):
                time.sleep(config.BATCH_DELAY_SECONDS)
                
    # Save to cache
    try:
        os.makedirs(config.DATA_DIR, exist_ok=True)
        
        cache_data = {
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "data": results
        }
        
        with open(config.CACHE_FILE_PATH, "w") as f:
            json.dump(cache_data, f, indent=2)
            
        console.print(f"[bold green]Successfully cached {len(results)} tickers.[/bold green]")
        
    except Exception as e:
        console.print(f"[bold red]Error saving cache:[/bold red] {e}")
        
    return results
