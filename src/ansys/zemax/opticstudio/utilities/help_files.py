"""Utility functions for retrieving help topic links for OpticStudio."""


def _get_base_help_url() -> str:
    """Get the base URL for OpticStudio help topics."""
    from ..launcher import get_zos

    b = "https://ansysproducthelpqa.win.ansys.com/account/secured?returnurl=/Views/Secured/Zemax/"
    ver = get_zos().version
    b += f"v{ver.epoch - 2000}{ver.major}{ver.patch:0>2d}"
    # TODO (sjr) Handle url localisation via OpticStudio preferences
    return f"{b}/en/OpticStudio_User_Guide/OpticStudio_Help/topics"


def get_help_topic_link(topic_name: str) -> str:
    """Get the help topic link for a specific topic."""
    base_url = _get_base_help_url()
    return f"{base_url}/{topic_name.replace(' ', '-')}.html"
