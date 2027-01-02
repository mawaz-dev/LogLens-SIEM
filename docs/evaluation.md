# Patch 12 — Synthetic detection evaluation

Metrics use explicitly labelled fixture IDs and report true positives, false
positives, false negatives, precision and recall. Precision/recall are null
when their denominator is zero. A false-positive rate is not reported because
the true-negative population is not defined by these fixtures. Results on
synthetic scenarios are regression signals only, not evidence of production
SIEM effectiveness. Add documented positive and benign fixtures before
comparing rule changes.
