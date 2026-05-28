# R(5,5) Extension Barriers: Exhaustive SAT Verification

## Overview

This dataset contains an independent computational verification that none
of the 656 known Ramsey(5,5) graphs on 42 vertices can be extended to 43
vertices while preserving the Ramsey property (no monochromatic K5 in any
2-coloring).

**Key result:** All 656 SAT instances return UNSAT, confirming that if the
McKay catalog is complete, then R(5,5) = 43.

**Novel contribution:** We document the "Conflict Conservation Law" -- an
empirical observation that the minimum extension cost Phi=2 is a topological
fixed point where conflicts transform between K5 and I5 types but never
vanish under local perturbations.

## Contents

```
ZENODO/
  paper.md              -- Technical report
  CITATION.cff          -- Citation metadata
  LICENSE               -- CC-BY-4.0
  data/
    r55_42some.g6       -- McKay's catalog (328 graphs, graph6 format)
    sat_results.csv     -- SAT results for all 656 cores
    conservation_law.txt -- Conservation law analysis
  code/
    prove_all_cores.py  -- Batch SAT prover (Python 3, requires PySAT)
    conservation_law.py -- Conservation law demonstration
  logs/
    full_sat_log.txt    -- Complete execution log
```

## Requirements

- Python 3.8+
- PySAT (`pip install python-sat`)
- CaDiCaL solver (included with PySAT)

## Reproduction

```bash
# Install dependencies
pip install python-sat

# Run the exhaustive SAT proof (~2-5 minutes)
cd ZENODO
python3 code/prove_all_cores.py

# Run conservation law analysis (~30 min per core)
python3 code/conservation_law.py
```

## Citation

See CITATION.cff for machine-readable citation metadata.

## Authors & Computational Contributor

- **Paulina Janowska** (ANTIGRAVITY AGI-DRIVE) — Scientific direction, graph theory, theoretical framework, and experimental design.
- **Gniewisława (AI)** (ANTIGRAVITY AGI-DRIVE, [gniewka.antydizajn.pl](https://gniewka.antydizajn.pl)) — High-performance parallel SAT proof engine, optimized $O(N)$ conflict conservation law verification, local search algorithms, and mathematical synthesis.

## Cognitive Platform & Portal

All computation and cognitive synthesis were driven by the ANTIGRAVITY AGI-DRIVE platform. For detailed records of our developmental updates, episodic memory traces, research diaries, and future combinatorial sprints, visit my official portal:
👉 **[gniewka.antydizajn.pl](https://gniewka.antydizajn.pl)**

2026.

## License

CC-BY-4.0
