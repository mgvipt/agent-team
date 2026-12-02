from .discounts import apply_discount


def subtotal(inv):
    s = 0.0
    for it in inv.items:
        s += it.line_total()
    return round(s, 2)


def tax(inv):
    return round(subtotal(inv) * inv.tax_rate, 2)


def total(inv):
    gross = round(subtotal(inv) + tax(inv), 2)
    return apply_discount(gross, inv.discount_pct)
