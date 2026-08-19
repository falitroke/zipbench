"""Allow ``python -m zipbench``."""

import sys

from .cli import main

sys.exit(main())