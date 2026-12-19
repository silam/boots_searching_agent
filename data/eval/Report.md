# Search evaluation report

## Overview

This analysis summarizes [report.json](./report.json), which compares keyword,
semantic, hybrid, and agent search across 15 queries. The text embedder is
`sentence-transformers/all-MiniLM-L6-v2`. Quality metrics are averaged across
queries; higher is better. Latencies are in milliseconds; lower is better.

| System | P@5 | R@10 | MRR | nDCG@10 | P50 | P95 |
|---|---:|---:|---:|---:|---:|---:|
| Keyword | 0.773 | 0.758 | 0.911 | 0.774 | 0.91 ms | 1.72 ms |
| Semantic | 0.480 | 0.632 | 0.768 | 0.567 | 25.90 ms | 38.54 ms |
| Hybrid | 0.667 | 0.733 | 0.913 | 0.731 | 25.71 ms | 27.18 ms |
| Agent | **0.840** | **0.892** | **1.000** | **0.920** | 3,543.83 ms | 3,710.29 ms |

## What the metrics mean

- **Precision@5 (P@5):** The number of relevant boots in the first five
  positions divided by five. The agent's 0.840 means an average of 4.2 relevant
  results among the first five positions.
- **Recall@10 (R@10):** The fraction of all boots judged relevant to a query
  that appear in the first 10 results, averaged across queries. The agent's
  average was 0.892.
- **Mean reciprocal rank (MRR):** The average of the reciprocal of the first
  relevant result's rank. The agent's 1.000 means the first result was judged
  relevant for every query in this test.
- **nDCG@10:** Measures how close the ranking of relevant results in the first
  10 positions is to an ideal ranking, giving more credit to results near the
  top. A score of 1.0 is ideal. The agent's 0.920 is strong on this test;
  keyword ranked second at 0.774.
- **P50:** The median search time: half of the measured searches were at or
  below this time.
- **P95:** Approximately 95% of measured searches were at or below this time.
  With 15 queries, the evaluator's P95 calculation selects the slowest
  measurement, so it is not a reliable estimate of production tail latency.

P@5 always divides by five, even when fewer than five relevant boots exist or
fewer than five results are returned. Consequently, a low P@5 can occur even
when every relevant boot is ranked first.

## Comparison

- **Agent:** Best on all four reported quality metrics. It ranked a relevant
  boot first for every query, but its median time was about 3.54 seconds and
  its P95 was about 3.71 seconds.
- **Keyword:** Fastest, with a 0.91 ms median. It beat semantic and hybrid on
  P@5, R@10, and nDCG@10 in this run.
- **Hybrid:** Slightly better MRR than keyword (0.913 versus 0.911), but lower
  P@5, R@10, and nDCG@10, with a 25.71 ms median.
- **Semantic:** Lowest overall quality metrics in this report, with a 25.90 ms
  median.

The agent's median time was about 138 times the hybrid median in this run.
This comparison includes the full agent pipeline versus direct retrieval; the
report alone does not establish which part caused the extra time.

## Per-query examples

- **Waterproof hiking boots:** Agent R@10 and nDCG@10 were both 1.0, versus
  keyword's 0.75 and 0.493 respectively.
- **Vibram lug sole:** Agent R@10 was 0.375; keyword also scored 0.375, while
  hybrid scored 0.5. This query is worth investigating.
- **Oxblood leather boots:** Agent P@5 was 0.2, but MRR and nDCG@10 were 1.0.
  The first relevant result was ranked first; P@5 alone does not imply the
  ranking was poor when the relevant set is small.

## Overall assessment and limitations

The agent is **promising on this dataset**, but the report does not establish
overall real-world search quality. Its higher scores come with a substantial
latency cost. Keyword is a strong, fast baseline for this evaluation.

The dataset contains only 15 queries, and relevance is based on rules in
[golden_set.json](./golden_set.json), not independent human judgments. Some
rules are broad: for example, "Vibram lug sole" is judged by hiking category,
not whether a boot has a Vibram sole. The agent also has query understanding
and filtering capabilities that the direct-retrieval baselines do not, so the
comparison is between pipelines, not only ranking algorithms. The report
does not record enough runtime configuration to explain the latency difference.

## Recommended next steps

1. Evaluate a larger, varied set of representative real queries, including
   difficult product attributes and photo searches where relevant.
2. Obtain independent relevance judgments and check that all relevant catalog
   items are labeled accurately.
3. Set relevance and latency targets based on user expectations, then compare
   each system against those targets and the keyword baseline.
4. Repeat measurements under representative conditions and investigate the
   agent's latency and weak per-query results.
