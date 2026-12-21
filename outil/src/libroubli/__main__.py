"""Lancement par « python -m libroubli », sans le lanceur libroubli.exe."""
import sys

from libroubli.cli import main

sys.exit(main())
