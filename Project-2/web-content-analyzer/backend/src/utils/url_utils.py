import socket
from urllib.parse import urlparse
import ipaddress


def validate_url(url: str) -> bool:
    """Validate URL for SSRF safety.

    - Allows only http and https schemes
    - Resolves hostname and blocks addresses that are loopback, private, link-local or unspecified
    - Returns False conservatively on any parsing or resolution error
    """
    if not url or not isinstance(url, str):
        return False

    try:
        parsed = urlparse(url)
    except Exception:
        return False

    if parsed.scheme not in ("http", "https"):
        return False

    host = parsed.hostname
    if not host:
        return False

    # Reject obvious local names
    if host.lower() in ("localhost", "127.0.0.1", "::1"):
        return False

    # Resolve host to one or more addresses and check each
    try:
        infos = socket.getaddrinfo(host, None)
    except Exception:
        return False

    for info in infos:
        sockaddr = info[4]
        ip = sockaddr[0]
        try:
            addr = ipaddress.ip_address(ip)
        except Exception:
            return False

        # Block loopback, private, link-local, unspecified addresses
        if addr.is_loopback or addr.is_private or addr.is_link_local or addr.is_unspecified:
            return False

    return True
