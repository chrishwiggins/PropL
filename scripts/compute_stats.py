#!/usr/bin/env python3
"""
Compute statistics on intuitionistic propositional logic proofs.
"""

import argparse
import json
import random
import statistics
import sys
from typing import Optional

from propositional_logic.random_gen.theorem_encoding import decode_prop, cumulative_number_props_with_n_internal_nodes
from propositional_logic.random_gen.proof_construction import construct_proof_top_level
from propositional_logic.random_gen.proof_fail_check import proof_has_failed
from propositional_logic.random_gen.consolidate_choices import commit_to_least_complex_success_choice
from propositional_logic.random_gen.proof_complexity import calculate_complexity
from propositional_logic.random_gen.data import Proof, FocusChoice, map_proof


def count_choices(proof: Proof) -> list:
    """Count the number of choices at each choice point in a proof."""
    choice_counts = []

    def collect_choices(p: Proof) -> Optional[Proof]:
        match p:
            case FocusChoice(choices):
                if len(choices) > 0:
                    choice_counts.append(len(choices))
                return None
            case _:
                return None

    map_proof(collect_choices, proof)
    return choice_counts


def count_internal_nodes(prop) -> int:
    """Count the number of internal nodes in a proposition."""
    from propositional_logic.random_gen.data import And, Or, Implies, Atom, PTrue, PFalse

    match prop:
        case And(l, r) | Or(l, r) | Implies(l, r):
            return 1 + count_internal_nodes(l) + count_internal_nodes(r)
        case Atom(_) | PTrue() | PFalse():
            return 0
        case _:
            return 0


def main():
    parser = argparse.ArgumentParser(description="Compute proof statistics")
    parser.add_argument("--num-vars", type=int, default=5, help="Number of propositional variables")
    parser.add_argument("--num-samples", type=int, default=100, help="Number of samples")
    parser.add_argument("--output", type=str, default=None, help="Output JSON file")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    random.seed(args.seed)

    complexities = []
    choice_counts_all = []
    internal_nodes = []
    provable_count = 0
    total_attempts = 0
    max_encoding = cumulative_number_props_with_n_internal_nodes(20, args.num_vars)

    print(f"Sampling {args.num_samples} provable theorems...", file=sys.stderr)

    while provable_count < args.num_samples:
        total_attempts += 1
        encoding = random.randint(0, min(max_encoding - 1, 10**30))
        prop = decode_prop(encoding, args.num_vars)
        proof = construct_proof_top_level(prop)

        if not proof_has_failed(proof):
            provable_count += 1
            simplified = commit_to_least_complex_success_choice(proof)
            complexities.append(calculate_complexity(simplified))
            choice_counts_all.extend(count_choices(proof))
            internal_nodes.append(count_internal_nodes(prop))

            if provable_count % 10 == 0:
                print(f"  {provable_count}/{args.num_samples}...", file=sys.stderr)

    stats = {
        "num_vars": args.num_vars,
        "num_samples": args.num_samples,
        "total_attempts": total_attempts,
        "provability_rate": provable_count / total_attempts,
        "complexity": {
            "mean": statistics.mean(complexities),
            "stdev": statistics.stdev(complexities) if len(complexities) > 1 else 0,
            "min": min(complexities),
            "max": max(complexities),
            "median": statistics.median(complexities),
        },
        "choices": {
            "mean": statistics.mean(choice_counts_all) if choice_counts_all else 0,
            "stdev": statistics.stdev(choice_counts_all) if len(choice_counts_all) > 1 else 0,
            "total": len(choice_counts_all),
        },
        "internal_nodes": {
            "mean": statistics.mean(internal_nodes),
            "stdev": statistics.stdev(internal_nodes) if len(internal_nodes) > 1 else 0,
        },
        "raw_complexities": complexities,
        "raw_internal_nodes": internal_nodes,
    }

    if args.output:
        with open(args.output, "w") as f:
            json.dump(stats, f, indent=2)
        print(f"Statistics written to {args.output}", file=sys.stderr)
    else:
        print(json.dumps(stats, indent=2))

    # Print summary
    print("\n--- Summary ---", file=sys.stderr)
    print(f"Provability rate: {stats['provability_rate']:.2%}", file=sys.stderr)
    print(f"Complexity: {stats['complexity']['mean']:.1f} +/- {stats['complexity']['stdev']:.1f}", file=sys.stderr)
    print(f"Choices per proof: {stats['choices']['mean']:.1f}", file=sys.stderr)


if __name__ == "__main__":
    main()
