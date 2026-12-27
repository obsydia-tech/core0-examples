from common import run

PERSON = {
    "name": "Leonie Artingstall",
    "email": "leonie.artingstall@example.com",
    "phone": "07700 900201",
}


def store(core0):
    for field_name, value in PERSON.items():
        token = core0.store("E-2001", field_name, value, purpose="example")
        print(f"{field_name:<6} {token}")


run(store)
