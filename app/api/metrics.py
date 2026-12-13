from prometheus_client import Counter, Histogram, Summary, Gauge, Info, Enum



# Prometheus metrics for monitoring the agent's performance and behavior.
# These metrics include latency for agent nodes, counts of guardrail blocks, zero-result searches, and grounding failures.
# Each metric is labeled and configured to provide insights into the agent's operation and potential issues.
# The metrics are intended to be used with Prometheus to monitor and alert on the agent's performance.
NODE_LATENCY = Histogram("agent_node_duration_seconds", "Agent node latency", ["node"],
                         buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5)) # Tracks the latency of agent nodes.
GUARDRAIL_BLOCKS = Counter("guardrail_blocks_total", "Requests blocked by input guard") # Tracks the number of requests blocked by the input guard.
ZERO_RESULTS = Counter("zero_results_total", "Searches that returned zero results") # Tracks the number of searches that returned zero results.
GROUNDING_FAILURES = Counter("grounding_failures_total", "Searches that failed grounding") # Tracks the number of searches that failed grounding.
    