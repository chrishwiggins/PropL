#!/usr/bin/env python3
"""
Generate visualizations for intuitionistic propositional logic proof analysis.
"""

import argparse
import json
import random
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from propositional_logic.random_gen.theorem_encoding import decode_prop, cumulative_number_props_with_n_internal_nodes
from propositional_logic.random_gen.proof_construction import construct_proof_top_level
from propositional_logic.random_gen.proof_fail_check import proof_has_failed
from propositional_logic.random_gen.consolidate_choices import commit_to_least_complex_success_choice
from propositional_logic.random_gen.proof_complexity import calculate_complexity
from propositional_logic.random_gen.data import And, Or, Implies, Atom, PTrue, PFalse


def count_internal_nodes(prop) -> int:
    """Count internal nodes in a proposition."""
    match prop:
        case And(l, r) | Or(l, r) | Implies(l, r):
            return 1 + count_internal_nodes(l) + count_internal_nodes(r)
        case Atom(_) | PTrue() | PFalse():
            return 0
        case _:
            return 0


def get_operator_distribution(prop) -> dict:
    """Count the distribution of operators in a proposition."""
    counts = {"And": 0, "Or": 0, "Implies": 0, "Atom": 0, "True": 0, "False": 0}

    def count(p):
        match p:
            case And(l, r):
                counts["And"] += 1
                count(l)
                count(r)
            case Or(l, r):
                counts["Or"] += 1
                count(l)
                count(r)
            case Implies(l, r):
                counts["Implies"] += 1
                count(l)
                count(r)
            case Atom(_):
                counts["Atom"] += 1
            case PTrue():
                counts["True"] += 1
            case PFalse():
                counts["False"] += 1

    count(prop)
    return counts


def collect_data(num_vars: int, num_samples: int):
    """Collect proof data for visualization."""
    complexities = []
    internal_nodes = []
    operators = {"And": 0, "Or": 0, "Implies": 0, "Atom": 0, "True": 0, "False": 0}
    provable_count = 0
    total_attempts = 0
    max_encoding = cumulative_number_props_with_n_internal_nodes(20, num_vars)

    print(f"Collecting data for {num_samples} provable theorems...", file=sys.stderr)

    while provable_count < num_samples:
        total_attempts += 1
        encoding = random.randint(0, min(max_encoding - 1, 10**30))
        prop = decode_prop(encoding, num_vars)
        proof = construct_proof_top_level(prop)

        if not proof_has_failed(proof):
            provable_count += 1
            simplified = commit_to_least_complex_success_choice(proof)
            complexities.append(calculate_complexity(simplified))
            internal_nodes.append(count_internal_nodes(prop))

            op_dist = get_operator_distribution(prop)
            for k, v in op_dist.items():
                operators[k] += v

            if provable_count % 20 == 0:
                print(f"  {provable_count}/{num_samples}...", file=sys.stderr)

    return {
        "complexities": complexities,
        "internal_nodes": internal_nodes,
        "operators": operators,
        "provability_rate": provable_count / total_attempts,
        "total_attempts": total_attempts,
    }


def plot_complexity_histogram(data: dict, output_dir: Path, num_vars: int):
    """Plot histogram of proof complexities."""
    plt.figure(figsize=(10, 6))
    plt.hist(data["complexities"], bins=30, edgecolor="black", alpha=0.7, color="steelblue")
    plt.xlabel("Proof Complexity (number of steps)", fontsize=12)
    plt.ylabel("Frequency", fontsize=12)
    plt.title(f"Distribution of Proof Complexity ({num_vars} variables)", fontsize=14)
    plt.axvline(np.mean(data["complexities"]), color="red", linestyle="--",
                label=f'Mean: {np.mean(data["complexities"]):.1f}')
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "complexity_histogram.png", dpi=150)
    plt.close()
    print(f"  Saved complexity_histogram.png", file=sys.stderr)


def plot_complexity_vs_nodes(data: dict, output_dir: Path, num_vars: int):
    """Plot proof complexity vs proposition size."""
    plt.figure(figsize=(10, 6))
    plt.scatter(data["internal_nodes"], data["complexities"], alpha=0.5, color="steelblue")
    plt.xlabel("Proposition Size (internal nodes)", fontsize=12)
    plt.ylabel("Proof Complexity", fontsize=12)
    plt.title(f"Proof Complexity vs Proposition Size ({num_vars} variables)", fontsize=14)

    # Add trend line
    z = np.polyfit(data["internal_nodes"], data["complexities"], 1)
    p = np.poly1d(z)
    x_line = np.linspace(min(data["internal_nodes"]), max(data["internal_nodes"]), 100)
    plt.plot(x_line, p(x_line), "r--", alpha=0.8, label=f"Trend: y={z[0]:.2f}x+{z[1]:.2f}")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "complexity_vs_size.png", dpi=150)
    plt.close()
    print(f"  Saved complexity_vs_size.png", file=sys.stderr)


def plot_operator_distribution(data: dict, output_dir: Path, num_vars: int):
    """Plot distribution of logical operators."""
    ops = data["operators"]
    labels = list(ops.keys())
    values = list(ops.values())

    plt.figure(figsize=(10, 6))
    colors = ["#4CAF50", "#2196F3", "#FF9800", "#9C27B0", "#E91E63", "#607D8B"]
    bars = plt.bar(labels, values, color=colors, edgecolor="black")

    plt.xlabel("Operator", fontsize=12)
    plt.ylabel("Total Count", fontsize=12)
    plt.title(f"Distribution of Logical Operators in Provable Theorems ({num_vars} variables)", fontsize=14)

    # Add value labels on bars
    for bar, val in zip(bars, values):
        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                 str(val), ha="center", va="bottom", fontsize=10)

    plt.tight_layout()
    plt.savefig(output_dir / "operator_distribution.png", dpi=150)
    plt.close()
    print(f"  Saved operator_distribution.png", file=sys.stderr)


def plot_summary(data: dict, output_dir: Path, num_vars: int, num_samples: int):
    """Create a summary figure with key statistics."""
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))

    # Complexity histogram
    ax1 = axes[0, 0]
    ax1.hist(data["complexities"], bins=20, edgecolor="black", alpha=0.7, color="steelblue")
    ax1.axvline(np.mean(data["complexities"]), color="red", linestyle="--")
    ax1.set_xlabel("Proof Complexity")
    ax1.set_ylabel("Frequency")
    ax1.set_title("Complexity Distribution")

    # Scatter plot
    ax2 = axes[0, 1]
    ax2.scatter(data["internal_nodes"], data["complexities"], alpha=0.5, color="steelblue")
    ax2.set_xlabel("Proposition Size")
    ax2.set_ylabel("Proof Complexity")
    ax2.set_title("Complexity vs Size")

    # Operator pie chart
    ax3 = axes[1, 0]
    ops = {k: v for k, v in data["operators"].items() if v > 0}
    colors = ["#4CAF50", "#2196F3", "#FF9800", "#9C27B0", "#E91E63", "#607D8B"]
    ax3.pie(ops.values(), labels=ops.keys(), autopct="%1.1f%%", colors=colors[:len(ops)])
    ax3.set_title("Operator Distribution")

    # Stats text
    ax4 = axes[1, 1]
    ax4.axis("off")
    stats_text = f"""
    PropL Statistics
    ----------------
    Variables: {num_vars}
    Samples: {num_samples}

    Provability Rate: {data['provability_rate']:.1%}

    Complexity:
      Mean: {np.mean(data['complexities']):.1f}
      Std:  {np.std(data['complexities']):.1f}
      Min:  {min(data['complexities'])}
      Max:  {max(data['complexities'])}

    Proposition Size:
      Mean: {np.mean(data['internal_nodes']):.1f}
      Max:  {max(data['internal_nodes'])}
    """
    ax4.text(0.1, 0.5, stats_text, fontsize=12, family="monospace",
             verticalalignment="center", transform=ax4.transAxes)

    plt.suptitle(f"PropL Analysis Summary ({num_vars} variables, {num_samples} samples)", fontsize=14)
    plt.tight_layout()
    plt.savefig(output_dir / "summary.png", dpi=150)
    plt.close()
    print(f"  Saved summary.png", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Generate proof visualizations")
    parser.add_argument("--num-vars", type=int, default=5, help="Number of propositional variables")
    parser.add_argument("--num-samples", type=int, default=100, help="Number of samples")
    parser.add_argument("--output-dir", type=str, default="fig", help="Output directory")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    random.seed(args.seed)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Collect data
    data = collect_data(args.num_vars, args.num_samples)

    # Generate figures
    print("Generating figures...", file=sys.stderr)
    plot_complexity_histogram(data, output_dir, args.num_vars)
    plot_complexity_vs_nodes(data, output_dir, args.num_vars)
    plot_operator_distribution(data, output_dir, args.num_vars)
    plot_summary(data, output_dir, args.num_vars, args.num_samples)

    # Save raw data
    with open(output_dir / "data.json", "w") as f:
        json.dump({
            "num_vars": args.num_vars,
            "num_samples": args.num_samples,
            "complexities": data["complexities"],
            "internal_nodes": data["internal_nodes"],
            "operators": data["operators"],
            "provability_rate": data["provability_rate"],
        }, f, indent=2)
    print(f"  Saved data.json", file=sys.stderr)

    print(f"\nAll figures saved to {output_dir}/", file=sys.stderr)


if __name__ == "__main__":
    main()
