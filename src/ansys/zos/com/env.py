"""Control environment settings for PyZOS."""

import logging


# TODO (sjr) Add any other necessary stuff to this, e.g., options for logging to
#            a file, plotting style defaults, etc.
def configure(log_level=logging.INFO, log_format="[%(levelname)s] (%(name)s): %(message)s"):
    """Configure PyZOS run-time environment settings.

    This function can be called immediately after importing PyZOS to set-up
    some useful environment settings.

    Parameters
    ----------
    log_level : int, optional; default = logging.INFO
        The logging level to which to set the root logger.
    """
    logging.basicConfig(level=log_level, format=log_format)
