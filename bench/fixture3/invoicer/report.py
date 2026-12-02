from .pricing import subtotal, tax, total


def text_report(inv):
    lines = ["Invoice %d for %s" % (inv.id, inv.customer)]
    for it in inv.items:
        lines.append("  %s x%d  %.2f" % (it.name, it.qty, round(it.qty * it.price, 2)))
    lines.append("Subtotal: %.2f" % subtotal(inv))
    lines.append("Tax: %.2f" % tax(inv))
    lines.append("Total: %.2f" % total(inv))
    return "\n".join(lines)


def csv_export(invoices):
    rows = ["id,customer,item,qty,price"]
    for inv in invoices:
        for it in inv.items:
            rows.append("%d,%s,%s,%d,%.2f" % (inv.id, inv.customer, it.name, it.qty, round(it.price, 2)))
    return "\n".join(rows) + "\n"
