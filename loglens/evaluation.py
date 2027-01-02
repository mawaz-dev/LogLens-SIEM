"""Transparent metrics for labelled synthetic detection fixtures."""
from __future__ import annotations
def binary_metrics(expected: set[str], detected: set[str]) -> dict:
    if not isinstance(expected,set) or not isinstance(detected,set): raise TypeError("inputs must be sets of IDs")
    if any(not isinstance(x,str) or not x for x in expected|detected): raise ValueError("IDs must be non-empty strings")
    tp=len(expected & detected); fp=len(detected-expected); fn=len(expected-detected)
    return {"true_positive":tp,"false_positive":fp,"false_negative":fn,
            "precision":tp/(tp+fp) if tp+fp else None,
            "recall":tp/(tp+fn) if tp+fn else None,
            "false_positive_rate_denominator_note":"true-negative population is not supplied"}
def evaluate_cases(cases: list[dict]) -> dict:
    totals={"true_positive":0,"false_positive":0,"false_negative":0}
    for case in cases:
        metrics=binary_metrics(set(case["expected"]),set(case["detected"]))
        for key in totals: totals[key]+=metrics[key]
    tp,fp,fn=(totals[k] for k in ("true_positive","false_positive","false_negative"))
    totals.update({"precision":tp/(tp+fp) if tp+fp else None,
                   "recall":tp/(tp+fn) if tp+fn else None,"case_count":len(cases)})
    return totals
