import json
import os

from .models import Task


class Store:
    """Keeps tasks in one JSON file."""

    def __init__(self, path):
        self.path = path

    def load(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as f:
            return [Task.from_dict(d) for d in json.load(f)]

    def save(self, tasks):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump([t.to_dict() for t in tasks], f)

    def add(self, title, tags=()):
        tasks = self.load()
        new_id = len(tasks) + 1
        t = Task(id=new_id, title=title, tags=list(tags))
        tasks.append(t)
        self.save(tasks)
        return t

    def complete(self, task_id):
        tasks = self.load()
        for t in tasks:
            if t.id == task_id:
                t.done = True
        self.save(tasks)

    def remove(self, task_id):
        tasks = [t for t in self.load() if t.id != task_id]
        self.save(tasks)
