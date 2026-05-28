#!/usr/bin/env python3
"""
prove_all_cores.py - Exhaustive SAT Extension Proof for R(5,5) McKay Cores
==========================================================================

For each of the 656 known Ramsey(5,5) graphs on 42 vertices (328 graphs
+ 328 complements from McKay's catalog), this script:

1. Parses the graph from graph6 format
2. Enumerates all K4 (4-cliques) and I4 (4-independent-sets)
3. Constructs a SAT formula over 42 Boolean variables representing the
   adjacency vector of a hypothetical 43rd vertex
4. Proves UNSAT via CaDiCaL, establishing that no extension to n=43
   exists with cost Phi=0

Output: sat_results.csv with one row per core.

References:
  - McKay, Radziszowski, Exoo (1997): Catalog of 656 R(5,5,42) graphs
  - Angeltveit & McKay (2024): R(5,5) <= 46, arXiv:2409.15709

Author: Paulina Janowska & Gniewislawa (ANTIGRAVITY AGI-DRIVE)
Date: 2026-05-28
"""

import csv
import os
import sys
import time
from itertools import combinations

# --- graph6 decoder ---

def graph6_to_adj(g6_str):
    """Decode a graph6 string into an adjacency matrix (list of lists)."""
    g6_str = g6_str.strip()
    if g6_str.startswith(">>graph6<<"):
        g6_str = g6_str[10:]

    data = [ord(c) - 63 for c in g6_str]
    idx = 0

    # Decode n
    if data[0] < 63:
        n = data[0]
        idx = 1
    elif data[0] == 63 and data[1] < 63:
        n = (data[1] << 12) | (data[2] << 6) | data[3]
        idx = 4
    else:
        n = (data[2] << 30) | (data[3] << 24) | (data[4] << 18) | \
            (data[5] << 12) | (data[6] << 6) | data[7]
        idx = 8

    # Decode edges
    adj = [[0] * n for _ in range(n)]
    bits = []
    for d in data[idx:]:
        for bit in range(5, -1, -1):
            bits.append((d >> bit) & 1)

    k = 0
    for j in range(1, n):
        for i in range(j):
            if k < len(bits) and bits[k]:
                adj[i][j] = 1
                adj[j][i] = 1
            k += 1

    return n, adj


def adj_to_masks(n, adj):
    """Convert adjacency matrix to bitmask representation."""
    masks = []
    for i in range(n):
        m = 0
        for j in range(n):
            if adj[i][j]:
                m |= (1 << j)
        masks.append(m)
    return masks


def complement_adj(n, adj):
    """Return the complement graph's adjacency matrix."""
    comp = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                comp[i][j] = 1 - adj[i][j]
    return comp


def verify_ramsey(n, adj):
    """Verify that graph has no K5 and no I5. Returns (k5_count, i5_count)."""
    k5 = 0
    i5 = 0
    masks = adj_to_masks(n, adj)
    for combo in combinations(range(n), 5):
        all_edges = True
        no_edges = True
        for i in range(5):
            for j in range(i + 1, 5):
                if adj[combo[i]][combo[j]]:
                    no_edges = False
                else:
                    all_edges = False
                if not all_edges and not no_edges:
                    break
            if not all_edges and not no_edges:
                break
        if all_edges:
            k5 += 1
        if no_edges:
            i5 += 1
    return k5, i5


def enumerate_k4_i4(n, adj):
    """Enumerate all K4 and I4 in the graph. Returns (k4_list, i4_list)."""
    masks = adj_to_masks(n, adj)
    k4_list = []
    i4_list = []

    for i in range(n):
        for j in range(i + 1, n):
            eij = (masks[i] >> j) & 1
            for k in range(j + 1, n):
                eik = (masks[i] >> k) & 1
                ejk = (masks[j] >> k) & 1

                if eij and eik and ejk:
                    # K3 found, extend to K4
                    for l in range(k + 1, n):
                        if ((masks[i] >> l) & 1) and \
                           ((masks[j] >> l) & 1) and \
                           ((masks[k] >> l) & 1):
                            k4_list.append((i, j, k, l))

                elif not eij and not eik and not ejk:
                    # I3 found, extend to I4
                    for l in range(k + 1, n):
                        if not ((masks[i] >> l) & 1) and \
                           not ((masks[j] >> l) & 1) and \
                           not ((masks[k] >> l) & 1):
                            i4_list.append((i, j, k, l))

    return k4_list, i4_list


def build_extension_sat(k4_list, i4_list, n=42):
    """
    Build SAT clauses for one-vertex extension.
    Variables x_1..x_42: x_i=1 means v43 is adjacent to vertex i.
    
    For each K4 {a,b,c,d}: clause [-a-1, -b-1, -c-1, -d-1]
      (v43 cannot be adjacent to all 4, else K5)
    
    For each I4 {a,b,c,d}: clause [a+1, b+1, c+1, d+1]
      (v43 must be adjacent to at least one, else I5)
    """
    clauses = []
    for (a, b, c, d) in k4_list:
        clauses.append([-(a + 1), -(b + 1), -(c + 1), -(d + 1)])
    for (a, b, c, d) in i4_list:
        clauses.append([(a + 1), (b + 1), (c + 1), (d + 1)])
    return clauses


def solve_sat(clauses, n_vars=42):
    """Solve SAT instance using PySAT CaDiCaL. Returns (is_sat, model, time)."""
    try:
        from pysat.solvers import Cadical153
        solver_class = Cadical153
    except ImportError:
        from pysat.solvers import Glucose4
        solver_class = Glucose4

    t0 = time.time()
    with solver_class() as solver:
        for c in clauses:
            solver.add_clause(c)
        is_sat = solver.solve()
        model = solver.get_model() if is_sat else None
    elapsed = time.time() - t0
    return is_sat, model, elapsed


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    base_dir = os.path.dirname(script_dir)
    g6_path = os.path.join(base_dir, "data", "r55_42some.g6")
    results_path = os.path.join(base_dir, "data", "sat_results.csv")
    log_path = os.path.join(base_dir, "logs", "full_sat_log.txt")

    if not os.path.exists(g6_path):
        # Try workspace root
        g6_path_alt = os.path.join(
            os.path.dirname(base_dir), "r55_42some.g6"
        )
        if os.path.exists(g6_path_alt):
            g6_path = g6_path_alt
        else:
            print(f"ERROR: Cannot find {g6_path}")
            sys.exit(1)

    print("=" * 72)
    print("R(5,5) EXHAUSTIVE SAT EXTENSION PROOF")
    print("All 656 McKay cores (328 + 328 complements)")
    print("=" * 72)

    with open(g6_path, "r") as f:
        lines = [l.strip() for l in f if l.strip()]

    print(f"Loaded {len(lines)} graph6 records from {g6_path}")
    total_graphs = len(lines) * 2  # each + complement
    print(f"Total variants to check (graph + complement): {total_graphs}")
    print()

    os.makedirs(os.path.dirname(results_path), exist_ok=True)
    os.makedirs(os.path.dirname(log_path), exist_ok=True)

    results = []
    all_unsat = True
    total_time = 0.0

    with open(log_path, "w") as logf:
        logf.write("R(5,5) Exhaustive SAT Extension Proof Log\n")
        logf.write(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        logf.write(f"Source: {g6_path}\n")
        logf.write("=" * 72 + "\n\n")

        for line_idx, g6_line in enumerate(lines):
            for variant in ["original", "complement"]:
                core_id = line_idx * 2 + (0 if variant == "original" else 1)
                n, adj = graph6_to_adj(g6_line)

                if variant == "complement":
                    adj = complement_adj(n, adj)

                # Verify Ramsey property
                k5, i5 = verify_ramsey(n, adj)
                is_ramsey = (k5 == 0 and i5 == 0)

                if not is_ramsey:
                    msg = (f"[{core_id:4d}/{total_graphs}] "
                           f"line={line_idx} {variant}: "
                           f"NOT Ramsey (K5={k5}, I5={i5}) -- SKIPPED")
                    print(msg)
                    logf.write(msg + "\n")
                    results.append({
                        "core_id": core_id,
                        "line_idx": line_idx,
                        "variant": variant,
                        "n": n,
                        "k4_count": -1,
                        "i4_count": -1,
                        "clause_count": -1,
                        "sat_result": "SKIP_NOT_RAMSEY",
                        "time_s": 0.0,
                        "is_ramsey": False,
                    })
                    continue

                # Enumerate K4/I4
                k4_list, i4_list = enumerate_k4_i4(n, adj)

                # Build and solve SAT
                clauses = build_extension_sat(k4_list, i4_list, n)
                is_sat, model, elapsed = solve_sat(clauses, n)
                total_time += elapsed

                result_str = "SAT" if is_sat else "UNSAT"
                if is_sat:
                    all_unsat = False

                msg = (f"[{core_id:4d}/{total_graphs}] "
                       f"line={line_idx} {variant}: "
                       f"K4={len(k4_list):5d} I4={len(i4_list):5d} "
                       f"clauses={len(clauses):5d} => {result_str} "
                       f"({elapsed:.4f}s)")
                print(msg)
                logf.write(msg + "\n")

                if is_sat:
                    eureka = (f"!!! EUREKA !!! Core {core_id} "
                              f"(line={line_idx}, {variant}) admits "
                              f"extension! Model: {model}")
                    print(eureka)
                    logf.write(eureka + "\n")
                    # Save the model
                    model_path = os.path.join(
                        base_dir, "data",
                        f"EUREKA_core{core_id}_model.txt"
                    )
                    with open(model_path, "w") as mf:
                        mf.write(f"Core ID: {core_id}\n")
                        mf.write(f"Line: {line_idx}\n")
                        mf.write(f"Variant: {variant}\n")
                        mf.write(f"Model: {model}\n")

                results.append({
                    "core_id": core_id,
                    "line_idx": line_idx,
                    "variant": variant,
                    "n": n,
                    "k4_count": len(k4_list),
                    "i4_count": len(i4_list),
                    "clause_count": len(clauses),
                    "sat_result": result_str,
                    "time_s": round(elapsed, 6),
                    "is_ramsey": True,
                })

        # Summary
        summary = "\n" + "=" * 72 + "\n"
        summary += "SUMMARY\n"
        summary += "=" * 72 + "\n"
        summary += f"Total cores checked: {len(results)}\n"
        sat_count = sum(1 for r in results if r["sat_result"] == "SAT")
        unsat_count = sum(1 for r in results if r["sat_result"] == "UNSAT")
        skip_count = sum(
            1 for r in results if r["sat_result"] == "SKIP_NOT_RAMSEY"
        )
        summary += f"SAT (extension possible): {sat_count}\n"
        summary += f"UNSAT (extension impossible): {unsat_count}\n"
        summary += f"Skipped (not Ramsey): {skip_count}\n"
        summary += f"Total SAT solving time: {total_time:.2f}s\n"

        if all_unsat and sat_count == 0 and skip_count == 0:
            summary += ("\nCONCLUSION: ALL 656 known Ramsey(5,5) graphs "
                        "on 42 vertices\n")
            summary += ("are UNSAT for one-vertex extension to n=43. "
                        "No counterexample\n")
            summary += "to R(5,5)=43 exists among known cores.\n"
        elif sat_count > 0:
            summary += ("\n!!! BREAKTHROUGH !!! At least one core admits "
                        "extension!\n")
            summary += "This would imply R(5,5) >= 44.\n"
        else:
            summary += (f"\nNote: {skip_count} cores were not valid "
                        f"Ramsey graphs.\n")

        print(summary)
        logf.write(summary)

    # Write CSV
    fieldnames = [
        "core_id", "line_idx", "variant", "n",
        "k4_count", "i4_count", "clause_count",
        "sat_result", "time_s", "is_ramsey"
    ]
    with open(results_path, "w", newline="") as csvf:
        writer = csv.DictWriter(csvf, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow(r)

    print(f"\nResults saved to: {results_path}")
    print(f"Full log saved to: {log_path}")

    sys.exit(0 if all_unsat else 42)


if __name__ == "__main__":
    main()
