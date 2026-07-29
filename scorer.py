"""
S&P 500 Stock Screener — Scoring Engine

This module implements the within-sector percentile ranking scoring engine.
"""

import config

def _get_raw_value_key(metric_name: str, metric_cfg: dict) -> str:
    """Return the correct key in the stock dict for a given metric's raw value."""
    if metric_cfg.get("computed"):
        return metric_name
    return metric_cfg.get("key")

def compute_metric_scores(stocks_data: list[dict], metrics_config: dict = None) -> list[dict]:
    if metrics_config is None:
        metrics_config = config.METRICS
        
    # Group by sector
    sectors = {}
    for i, stock in enumerate(stocks_data):
        sector = stock.get("sector")
        if sector not in sectors:
            sectors[sector] = []
        sectors[sector].append(i)
        
    for sector, indices in sectors.items():
        for metric_name, metric_cfg in metrics_config.items():
            raw_key = _get_raw_value_key(metric_name, metric_cfg)
            if not raw_key:
                continue
                
            lower_is_better = metric_cfg.get("lower_is_better", False)
            
            valid_indices = []
            for idx in indices:
                val = stocks_data[idx].get(raw_key)
                if val is not None:
                    valid_indices.append(idx)
            
            total = len(valid_indices)
            if total == 0:
                continue
                
            # Compute sector avg
            total_val = sum(stocks_data[idx][raw_key] for idx in valid_indices)
            sector_avg = total_val / total
            
            # Compute rank and score
            for idx in valid_indices:
                val = stocks_data[idx][raw_key]
                if lower_is_better:
                    # lower is better -> count how many are strictly greater (worse)
                    rank_position = sum(1 for other_idx in valid_indices if stocks_data[other_idx][raw_key] > val)
                    # better count for ranking -> how many are strictly less
                    better_count = sum(1 for other_idx in valid_indices if stocks_data[other_idx][raw_key] < val)
                else:
                    # higher is better -> count how many are strictly less (worse)
                    rank_position = sum(1 for other_idx in valid_indices if stocks_data[other_idx][raw_key] < val)
                    # better count for ranking -> how many are strictly greater
                    better_count = sum(1 for other_idx in valid_indices if stocks_data[other_idx][raw_key] > val)
                
                if total > 1:
                    score = (rank_position / (total - 1)) * 100.0
                else:
                    score = 50.0
                    
                sector_rank = better_count + 1
                
                stocks_data[idx][f"{metric_name}_score"] = score
                stocks_data[idx][f"{metric_name}_sector_rank"] = sector_rank
                stocks_data[idx][f"{metric_name}_sector_count"] = total
                stocks_data[idx][f"{metric_name}_sector_avg"] = sector_avg
                
    return stocks_data

def compute_composite_scores(stocks_data: list[dict], metrics_config: dict = None) -> list[dict]:
    if metrics_config is None:
        metrics_config = config.METRICS
        
    for stock in stocks_data:
        total_weight = 0.0
        available_metrics = []
        for metric_name, metric_cfg in metrics_config.items():
            score_key = f"{metric_name}_score"
            if stock.get(score_key) is not None:
                available_metrics.append((metric_name, metric_cfg.get("weight", 0.0), stock[score_key]))
                total_weight += metric_cfg.get("weight", 0.0)
                
        if total_weight > 0:
            composite = 0.0
            for name, w, score in available_metrics:
                renorm_w = w / total_weight
                composite += renorm_w * score
            stock["composite_score"] = composite
            stock["metrics_available"] = len(available_metrics)
        else:
            stock["composite_score"] = 0.0
            stock["metrics_available"] = 0
            
    # Sort entire list by composite_score desc
    stocks_data.sort(key=lambda x: x.get("composite_score", 0.0), reverse=True)
    
    # Compute overall rank
    for i, stock in enumerate(stocks_data):
        stock["composite_rank_overall"] = i + 1
        
    # Compute sector rank and sector_total
    sector_counts = {}
    for stock in stocks_data:
        sector = stock.get("sector")
        if stock.get("metrics_available", 0) > 0:
            sector_counts[sector] = sector_counts.get(sector, 0) + 1
            
    sector_current_rank = {}
    for stock in stocks_data:
        sector = stock.get("sector")
        if stock.get("metrics_available", 0) > 0:
            current = sector_current_rank.get(sector, 1)
            stock["composite_rank_sector"] = current
            stock["sector_total"] = sector_counts.get(sector, 0)
            sector_current_rank[sector] = current + 1
        else:
            stock["composite_rank_sector"] = None
            stock["sector_total"] = sector_counts.get(sector, 0)
            
    return stocks_data

def filter_by_threshold(stocks_data: list[dict], threshold: float) -> list[dict]:
    return [s for s in stocks_data if s.get("composite_score", 0.0) >= threshold]

def rank_by_metric(stocks_data: list[dict], metric_name: str) -> list[dict]:
    score_key = f"{metric_name}_score"
    
    def sort_key(stock):
        score = stock.get(score_key)
        if score is not None:
            return (0, -score)
        return (1, 0.0)
        
    return sorted(stocks_data, key=sort_key)
