import json
import os

from .models import Invoice


class Store:
    """Keeps invoices in one JSON file (a bare list of invoices)."""

    def __init__(self, path):
        self.path = path

    def load(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as f:
            return [Invoice.from_dict(d) for d in json.load(f)]

    def save(self, invoices):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump([i.to_dict() for i in invoices], f)

    def add(self, invoice):
        invs = self.load()
        invoice.id = len(invs) + 1
        invs.append(invoice)
        self.save(invs)
        return invoice

    def get(self, inv_id):
        for i in self.load():
            if i.id == inv_id:
                return i
        return None
