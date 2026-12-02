#!/usr/bin/env python3
'Reproduce both 14-step series averages from saved inputs.'
from evaluate_incremental import averages_only

if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()
    averages_only()
