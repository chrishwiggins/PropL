#!/usr/bin/env python3
"""
Generate verified Lean 4 proofs for intuitionistic propositional logic theorems.
This script generates v1 output (Lean proofs) which can be verified by the Lean compiler.
"""

import argparse
import json
import os
import random
import subprocess
import sys
from pathlib import Path

from propositional_logic.random_gen.theorem_encoding import decode_prop, cumulative_number_props_with_n_internal_nodes
from propositional_logic.random_gen.proof_construction import construct_proof_top_level
from propositional_logic.random_gen.proof_fail_check import proof_has_failed
from propositional_logic.random_gen.to_lean import to_lean_theorem_and_proof
from propositional_logic.random_gen.consolidate_choices import commit_to_least_complex_success_choice
from propositional_logic.random_gen.assumption_renaming import rename_assumption_top_level
from propositional_logic.random_gen.proof_complexity import calculate_complexity


def verify_lean_proof(lean_text: str, lean_repl_path: str) -> bool:
    """Verify a Lean proof using the REPL."""
    # Remove comments for verification
    lines = lean_text.split('\n')
    clean_lines = [l for l in lines if not l.strip().startswith('--')]
    clean_text = '\n'.join(clean_lines)

    input_str = json.dumps({"cmd": clean_text})

    try:
        result = subprocess.run(
            ["lake", "exec", "repl"],
            input=input_str,
            capture_output=True,
            text=True,
            cwd=lean_repl_path,
            timeout=30,
            env={**os.environ, "PATH": os.path.expanduser("~/.elan/bin") + ":" + os.environ.get("PATH", "")}
        )
        output = json.loads(result.stdout)
        # Check for errors
        messages = output.get("messages", [])
        errors = [m for m in messages if m.get("severity") == "error"]
        return len(errors) == 0
    except Exception as e:
        print(f"Verification error: {e}", file=sys.stderr)
        return False


def generate_datapoint(encoding: int, num_vars: int, output_dir: Path, verify: bool = False, lean_repl_path: str = None):
    """Generate a single datapoint."""
    prop = decode_prop(encoding, num_vars)
    proof = construct_proof_top_level(prop)

    if proof_has_failed(proof):
        return None

    lean_proof = rename_assumption_top_level(commit_to_least_complex_success_choice(proof))
    lean_text = to_lean_theorem_and_proof(num_vars, prop, lean_proof)
    complexity = calculate_complexity(lean_proof)

    # Verify if requested
    if verify and lean_repl_path:
        if not verify_lean_proof(lean_text, lean_repl_path):
            print(f"  WARNING: Proof verification failed for encoding {encoding}", file=sys.stderr)
            return None

    # Save to file
    output_file = output_dir / f"thm_{num_vars}_vars_{encoding}.lean"
    with open(output_file, "w") as f:
        f.write(lean_text)

    return {
        "encoding": encoding,
        "proposition": str(prop),
        "complexity": complexity,
        "file": str(output_file),
    }


def main():
    parser = argparse.ArgumentParser(description="Generate verified Lean proofs for IPL theorems")
    parser.add_argument("--num-vars", type=int, default=5, help="Number of propositional variables")
    parser.add_argument("--num-proofs", type=int, default=100, help="Number of proofs to generate")
    parser.add_argument("--output-dir", type=str, default="data_5_vars", help="Output directory")
    parser.add_argument("--verify", action="store_true", help="Verify proofs with Lean REPL")
    parser.add_argument("--lean-repl", type=str, default="../lean-repl", help="Path to lean-repl")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--min-complexity", type=int, default=2, help="Minimum proof complexity")
    args = parser.parse_args()

    random.seed(args.seed)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    max_encoding = cumulative_number_props_with_n_internal_nodes(20, args.num_vars)

    results = []
    attempts = 0
    max_attempts = args.num_proofs * 20  # Allow many attempts since not all theorems are provable

    print(f"Generating {args.num_proofs} Lean proofs with {args.num_vars} variables...", file=sys.stderr)
    if args.verify:
        print(f"Verification enabled using {args.lean_repl}", file=sys.stderr)

    while len(results) < args.num_proofs and attempts < max_attempts:
        attempts += 1
        encoding = random.randint(0, min(max_encoding - 1, 10**30))

        # Quick check if provable and complex enough
        prop = decode_prop(encoding, args.num_vars)
        proof = construct_proof_top_level(prop)
        if proof_has_failed(proof):
            continue

        simplified = commit_to_least_complex_success_choice(proof)
        if calculate_complexity(simplified) < args.min_complexity:
            continue

        result = generate_datapoint(
            encoding, args.num_vars, output_dir,
            verify=args.verify, lean_repl_path=args.lean_repl
        )

        if result:
            results.append(result)
            if len(results) % 10 == 0:
                print(f"  Generated {len(results)}/{args.num_proofs} proofs...", file=sys.stderr)

    # Save manifest
    manifest_file = output_dir / "manifest.json"
    with open(manifest_file, "w") as f:
        json.dump({
            "num_vars": args.num_vars,
            "num_proofs": len(results),
            "proofs": results,
        }, f, indent=2)

    print(f"\nGenerated {len(results)} proofs in {output_dir}/", file=sys.stderr)
    print(f"Manifest saved to {manifest_file}", file=sys.stderr)

    # Print summary stats
    if results:
        complexities = [r["complexity"] for r in results]
        print(f"Complexity: min={min(complexities)}, max={max(complexities)}, avg={sum(complexities)/len(complexities):.1f}", file=sys.stderr)


if __name__ == "__main__":
    main()
