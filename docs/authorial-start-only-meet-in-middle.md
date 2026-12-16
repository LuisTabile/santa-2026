# Start-Only Meet-in-the-Middle Pilot

## Hypothesis

The native reverse search depends on values already present in an authorial candidate DAG. A bounded meet-in-the-middle search using only puzzle starting values could find short target expressions independently of that incumbent graph.

## Bounded census

For 16 practice puzzles labeled `independent` or `mixed`, the prototype generated distinct exact positive values from the starting values with minimum expression cost up to three operations. Each target was then checked against one final arithmetic operation whose two operands were in that start-only catalog. All intermediates were required to remain within `value_limit`, and division was exact.

The catalogs ranged from 32 to 4,922 distinct values. Fifteen of the 16 puzzles had no target decomposition with at most three catalog operations on either side plus one final operation (seven total). The remaining case had one hit at cost five, but its existing adaptive-radix program was already only 49 instructions. The other incumbents ranged from 375 to 782 instructions. This pass found no plausible broad coverage and did not synthesize or replay a full alternative program.

A shallower cost-two catalog had zero target hits on the first ten cases. Expanding the catalog to cost three increased it to at most 4,922 values while remaining below 0.22 seconds per puzzle in this Python census.

## Decision

The experiment did not provide evidence to implement a full start-only meet-in-the-middle compiler. Exact random-like targets rarely intersected this shallow start-generated catalog. The authorial scored candidate remains 229,041; no score change is claimed. No public program rows or code were used.

This result does not rule out a deeper or target-directed search with stronger factor/residual proposals, but broadening the expression catalog alone is not justified by this sample.
