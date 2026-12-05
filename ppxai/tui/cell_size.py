"""Make textual-image's terminal cell-size probe safe on an unsized terminal.

textual-image (0.8.5) runs ``get_cell_size()`` when ``textual_image.widget``
is imported. When stdout is a terminal it divides the screen's pixel size by
its rows and columns, and catches only ``OSError``. A terminal that reports
0 rows and 0 columns (a fresh pty, ``script`` with no size, some ssh or
container ``-t`` sessions) raises ``ZeroDivisionError`` and ppxaide died at
startup.

``prime_cell_size()`` runs the probe first. If it fails, it stores
textual-image's own default (10x20 px, its "VT340 sizes") in the probe's
cache, so the widget import and every later ``get_cell_size()`` call return
that instead of dividing. The cache attribute is private to textual-image;
``tests/test_unsized_terminal.py`` pins it, and its control test fails once
textual-image handles this itself, so the shim can then be dropped.
"""

import logging

try:
    from textual_image._terminal import CellSize, TerminalError, get_cell_size
except ImportError:  # the [tui] extra is not installed
    CellSize = None
    TerminalError = None
    get_cell_size = None

logger = logging.getLogger(__name__)

DEFAULT_CELL_SIZE = (10, 20)
"""textual-image's fallback when the terminal won't say (width, height px)."""


def prime_cell_size() -> None:
    """Fill textual-image's cell-size cache, falling back to its default."""
    if get_cell_size is None:
        return
    try:
        get_cell_size()
    except (ArithmeticError, TerminalError) as e:
        logger.debug("Terminal cell size unavailable (%s); using %s", e, DEFAULT_CELL_SIZE)
        get_cell_size._result = CellSize(*DEFAULT_CELL_SIZE)
