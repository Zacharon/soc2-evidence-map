"""One command: validate the control map, verify the evidence, run the negative
controls, and rewrite the matrix, the gap report and the README tables.

    python demo.py              text output, rewrites reports/ if they changed
    python demo.py --json       the same result as JSON
    python demo.py --check      write nothing; fail if anything committed is stale
    python demo.py --collect    re-read the evidence repositories and rewrite the manifest
    python demo.py --help       every option

Exit codes: 0 accepted, 1 something was rejected, 2 the command could not run.
"""

import sys

from soc2map.cli import main

if __name__ == "__main__":
    sys.exit(main())
