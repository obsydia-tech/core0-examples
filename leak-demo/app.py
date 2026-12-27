import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from shop import STORAGE, Shop

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{title}</title><style>
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 46rem; margin: 2rem auto; padding: 0 1rem; color: #1c2430; }}
table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
th, td {{ text-align: left; padding: .5rem; border-bottom: 1px solid #d5dbe3; }}
.mode {{ color: #56616f; }}
</style></head><body><p class="mode">Demo shop, storage: {mode}</p><h1>{title}</h1>{body}</body></html>"""


def table(head, rows):
    top = "".join(f"<th>{escape(cell)}</th>" for cell in head)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f"<table><tr>{top}</tr>{body}</table>"


def customer_list(shop):
    rows = [
        (f'<a href="/customer/{escape(c["customer_no"])}">{escape(c["customer_no"])}</a>', escape(c["name"]))
        for c in shop.customers()
    ]
    return "Customers", table(("Number", "Name"), rows)


def customer_page(shop, customer_no):
    customer = shop.customer(customer_no)
    if customer is None:
        return None
    details = [(escape(key.capitalize()), escape(customer[key])) for key in ("email", "phone", "address")]
    orders = [
        (escape(o["order_no"]), escape(o["item"]), f"£{o['pence'] / 100:.2f}", escape(o["ordered_on"]))
        for o in shop.orders(customer_no)
    ]
    body = table(("Contact", ""), details) + table(("Order", "Item", "Price", "Date"), orders)
    return customer["name"], body + '<p><a href="/">All customers</a></p>'


def make_handler(shop):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            status, page = 200, None
            try:
                if path == "/":
                    page = customer_list(shop)
                elif path.startswith("/customer/"):
                    page = customer_page(shop, path.removeprefix("/customer/"))
            except Exception as error:
                status, page = 502, ("Something went wrong", f"<p>{escape(str(error))}</p>")
            if page is None:
                status, page = 404, ("Not found", '<p><a href="/">All customers</a></p>')
            title, body = page
            data = PAGE.format(title=escape(title), mode=shop.mode, body=body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return Handler


def main():
    parser = argparse.ArgumentParser(description="The demo shop, on localhost only")
    parser.add_argument("--storage", choices=STORAGE, required=True)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    shop = Shop(args.storage)
    if not shop.path.exists():
        parser.exit(1, "No database yet, run: python3 demo.py create\n")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(shop))
    print(f"http://127.0.0.1:{args.port}/ (storage: {args.storage}), stop with Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
