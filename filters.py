"""
Filters module for S&P 500 Stock Screener.

Applies soft pre-filters to exclude extreme outlier stocks before scoring.
"""

import copy
import operator as op
import config

# Operator string to function mapping
OPERATORS = {
    "<": op.lt,
    ">": op.gt,
    "<=": op.le,
    ">=": op.ge,
    "==": op.eq,
    "!=": op.ne
}

def _evaluate_condition(stock: dict, key: str, operator_str: str, value) -> bool:
    """Evaluates a single condition against a stock's data."""
    stock_val = stock.get(key)
    if stock_val is None:
        return False
    
    op_func = OPERATORS.get(operator_str)
    if not op_func:
        raise ValueError(f"Unsupported operator: {operator_str}")
        
    try:
        return op_func(stock_val, value)
    except TypeError:
        return False

def apply_soft_filters(stocks_data: list[dict], filter_rules: list[dict] = None) -> tuple[list[dict], list[dict]]:
    """
    Applies filter rules to a list of stock dictionaries.
    Returns (passed_stocks, excluded_stocks).
    """
    if filter_rules is None:
        filter_rules = config.SOFT_FILTERS
        
    passed_stocks = []
    excluded_stocks = []
    
    for stock in stocks_data:
        excluded = False
        excluded_reason = None
        
        for rule in filter_rules:
            logic = rule.get("logic", "AND").upper()
            conditions = rule.get("conditions", [])
            
            if not conditions:
                continue
                
            results = [_evaluate_condition(stock, key, op_str, val) for key, op_str, val in conditions]
            
            if logic == "AND":
                match = all(results)
            elif logic == "OR":
                match = any(results)
            else:
                match = False
                
            if match:
                excluded = True
                excluded_reason = rule.get("name", "Unknown Rule")
                break
                
        if excluded:
            stock_copy = copy.deepcopy(stock)
            stock_copy["excluded_reason"] = excluded_reason
            excluded_stocks.append(stock_copy)
        else:
            passed_stocks.append(stock)
            
    return passed_stocks, excluded_stocks

def summarize_exclusions(excluded: list[dict]) -> str:
    """Returns a human-readable summary string of excluded stocks."""
    if not excluded:
        return "No stocks excluded by pre-filters."
        
    reasons = {}
    for stock in excluded:
        reason = stock.get("excluded_reason", "Unknown Reason")
        reasons[reason] = reasons.get(reason, 0) + 1
        
    parts = []
    for reason, count in reasons.items():
        parts.append(f"{count} ({reason})")
        
    total_excluded = len(excluded)
    summary = f"{total_excluded} stocks excluded: " + ", ".join(parts)
    return summary
