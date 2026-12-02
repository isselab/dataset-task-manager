#!/usr/bin/env python3
'Reproduce the matched 14-step base/v2 comparison and averages.'
from evaluate_incremental import averages_only

if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()
    averages_only()
