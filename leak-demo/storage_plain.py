def protect(customers):
    return customers


def reveal(customer, fields):
    return {field: customer[field] for field in fields}


def forget(customer_no):
    pass
