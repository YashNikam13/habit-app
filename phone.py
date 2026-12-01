import socket
from urllib.parse import urlsplit

import segno
from flask import Blueprint, render_template, request

bp = Blueprint("phone", __name__)

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def lan_ip():
    """This computer's address on the Wi-Fi network, or None if it has none.

    Connecting a UDP socket doesn't send anything; it only makes the operating
    system pick the network interface it would use.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))
        return sock.getsockname()[0]
    except OSError:
        return None
    finally:
        sock.close()


def phone_url():
    """The address a phone should open, and whether the app is running locally."""
    address = urlsplit(request.host_url)
    if address.hostname not in LOCAL_HOSTS:
        return request.host_url, False
    ip = lan_ip()
    if ip is None:
        return None, True
    port = f":{address.port}" if address.port else ""
    return f"{address.scheme}://{ip}{port}/", True


@bp.route("/phone")
def show():
    url, local = phone_url()
    qr_svg = segno.make(url, error="m").svg_inline(scale=6, dark="#2e2420") if url else None
    return render_template("phone.html", url=url, local=local, qr_svg=qr_svg)
