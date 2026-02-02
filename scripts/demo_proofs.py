#!/usr/bin/env python3
"""
Generate sample intuitionistic propositional logic proofs.
This demo works without Lean REPL - it generates proofs using the pure Python logic.
"""

import argparse
import random
import sys
from pathlib import Path

from propositional_logic.random_gen.theorem_encoding import decode_prop, cumulative_number_props_with_n_internal_nodes
from propositional_logic.random_gen.proof_construction import construct_proof_top_level
from propositional_logic.random_gen.proof_fail_check import proof_has_failed
from propositional_logic.random_gen.to_lean import to_lean_theorem_and_proof
from propositional_logic.random_gen.consolidate_choices import commit_to_least_complex_success_choice
from propositional_logic.random_gen.assumption_renaming import rename_assumption_top_level
from propositional_logic.random_gen.proof_complexity import calculate_complexity


def find_provable_theorems(num_vars: int, num_samples: int, max_attempts: int = 100000):
    """Find provable theorems by random sampling."""
    provable = []
    # Use propositions with up to 20 internal nodes as the search space
    max_encoding = cumulative_number_props_with_n_internal_nodes(20, num_vars)

    for _ in range(max_attempts):
        if len(provable) >= num_samples:
            break

        encoding = random.randint(0, min(max_encoding - 1, 10**30))
        prop = decode_prop(encoding, num_vars)
        proof = construct_proof_top_level(prop)

        if not proof_has_failed(proof):
            provable.append((encoding, prop, proof))

    return provable


def main():
    parser = argparse.ArgumentParser(description="Generate sample IPL proofs")
    parser.add_argument("--num-vars", type=int, default=5, help="Number of propositional variables")
    parser.add_argument("--num-samples", type=int, default=10, help="Number of proofs to generate")
    parser.add_argument("--output", type=str, default=None, help="Output file (default: stdout)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    random.seed(args.seed)

    output = open(args.output, "w") if args.output else sys.stdout

    try:
        output.write(f"# PropL Demo: {args.num_samples} Intuitionistic Propositional Logic Proofs\n")
        output.write(f"# Variables: p1, p2, ..., p{args.num_vars}\n")
        output.write("=" * 70 + "\n\n")

        print(f"Finding {args.num_samples} provable theorems...", file=sys.stderr)
        theorems = find_provable_theorems(args.num_vars, args.num_samples)
        print(f"Found {len(theorems)} provable theorems", file=sys.stderr)

        for i, (encoding, prop, proof) in enumerate(theorems, 1):
            lean_proof = rename_assumption_top_level(commit_to_least_complex_success_choice(proof))
            lean_text = to_lean_theorem_and_proof(args.num_vars, prop, lean_proof)
            complexity = calculate_complexity(lean_proof)

            output.write(f"# Theorem {i} (encoding={encoding}, complexity={complexity})\n")
            output.write(f"# Proposition: {prop}\n")
            output.write(lean_text)
            output.write("\n" + "-" * 70 + "\n\n")

        output.write(f"# Generated {len(theorems)} proofs\n")

    finally:
        if args.output:
            output.close()
            print(f"Output written to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
