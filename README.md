# Core0 examples

Small programs that show how an application works with [Core0](https://obsydia.tech/core0), a self-hosted vault for personal data. The application stores tokens, Core0 keeps the values.

They run on the free [Community Edition](https://obsydia.tech/core0/community) and need only Python 3.11 or newer, with no packages to install. This repository does not contain Core0 itself.

| Folder | What it shows |
| --- | --- |
| [leak-demo](leak-demo) | One shop stored twice, with personal data and with tokens. Both databases leak. |
| [examples](examples) | Store a person, read a token, import a CSV file, erase a person. |

`core0_client.py` is the small client that the examples share.

## Connect to your Core0

The programs read three environment variables:

| Variable | Value |
| --- | --- |
| `CORE0_URL` | Address of the connector, such as `https://192.0.2.10:8443` |
| `CORE0_API_KEY` | Application API key. In the Community Edition panel: Account, API Key, Generate new API key. It is shown once, and a new key stops the previous one |
| `CORE0_FINGERPRINT` | SHA-256 fingerprint of the connector's certificate |

The connector uses a self-signed certificate, so the client checks its fingerprint and sends nothing, the API key included, when it does not match. Read the fingerprint on the connector machine itself, not over the network:

```bash
openssl s_client -connect 127.0.0.1:8443 </dev/null 2>/dev/null | openssl x509 -noout -fingerprint -sha256
```

Then, where you run the examples:

```bash
export CORE0_URL=https://192.0.2.10:8443
export CORE0_FINGERPRINT=paste-the-fingerprint
printf 'API key: '; read -rs CORE0_API_KEY; export CORE0_API_KEY; echo
```

## Data

Every person here is invented. E-mail addresses use `example.com` and phone numbers come from the range Ofcom reserves for fiction. Do not put real personal data into these examples.

## Licence

Apache-2.0, see [LICENSE](LICENSE). The API is described at [obsydia.tech/docs/api](https://obsydia.tech/docs/api).
