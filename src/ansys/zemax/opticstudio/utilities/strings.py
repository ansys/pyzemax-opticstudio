"""String manipulation and helper function utilities."""


def make_flag_str(flag: bool, true_word: str = "on", false_word: str = "off") -> str:
    """Make a string with toggled true or false word depending on `flag`."""
    return true_word if flag else false_word
