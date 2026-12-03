"""Backward-compatible entrypoint. Prefer: python -m cli <command>."""

from cli import main

if __name__ == "__main__":
    import sys

    # Default behavior: same as before (analyze deep sums, left, depth 2).
    if len(sys.argv) == 1:
        main(
            [
                "analyze-deep-sums",
                "--output-sums",
                "deep_sums_2_left.csv",
                "--depth",
                "2",
                "--direction",
                "left",
            ]
        )
    else:
        main(sys.argv[1:])