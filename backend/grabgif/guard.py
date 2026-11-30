"""URL guard: the first thing every link and every redirect passes through.

Stops server-side request forgery (SSRF): only allowlisted public sites, only http(s),
and the host must resolve to public IP addresses only.
"""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlsplit, urlunsplit

from .config import settings


class Blocked(ValueError):
    """The URL is not allowed. The message is safe to show to users."""


TRACKING_PARAMS = {"s", "t", "si", "ref", "ref_src", "utm_source", "utm_medium", "utm_campaign", "utm_content"}


def host_matches(host: str, domains: tuple[str, ...]) -> bool:
    host = host.lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in domains)


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def canonical(url: str) -> str:
    """Stable form of a link so the same post always maps to the same cache key."""
    p = urlsplit(url.strip())
    host = (p.hostname or "").lower().removeprefix("www.").removeprefix("mobile.")
    if host in ("twitter.com", "fxtwitter.com", "vxtwitter.com"):
        host = "x.com"
    query = "&".join(kv for kv in p.query.split("&") if kv and kv.split("=")[0] not in TRACKING_PARAMS)
    return urlunsplit(("https", host, p.path.rstrip("/") or "/", query, ""))


def _public_ips(host: str) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror as e:
        raise Blocked(f"could not resolve {host}") from e
    ips = sorted({i[4][0] for i in infos})
    for ip in ips:
        addr = ipaddress.ip_address(ip.split("%")[0])
        if not addr.is_global or addr.is_multicast:
            raise Blocked("that address is not reachable from here")
    return ips


def check(url: str, *, media: bool = False, resolve: bool = True) -> str:
    """Return the URL if it is allowed, else raise Blocked.

    media=False: a link a user submitted (must be an allowlisted site).
    media=True:  a file we are about to download (must be on an allowlisted media host).
    """
    p = urlsplit(url)
    if p.scheme not in ("http", "https"):
        raise Blocked("only http and https links are supported")
    if p.username or p.password:
        raise Blocked("links with credentials are not allowed")
    host = (p.hostname or "").lower()
    if not host:
        raise Blocked("that does not look like a link")
    if _is_ip(host):
        raise Blocked("links to IP addresses are not allowed")
    allowed = settings().allowed_media_hosts + settings().allowed_sites if media else settings().allowed_sites
    if not host_matches(host, allowed):
        raise Blocked("this site is not supported yet")
    if resolve:
        _public_ips(host)
    return url
