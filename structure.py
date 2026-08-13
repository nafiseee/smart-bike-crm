import os

# Папки, которые нам точно не нужны в отчете (и на Гитхабе тоже)
IGNORE_DIRS = {'.git', 'venv', 'env', '.venv', '__pycache__', 'mongo_backup', 'logs', '.idea', '.vscode'}

def print_tree(startpath, prefix=""):
    try:
        items = [d for d in os.listdir(startpath) if d not in IGNORE_DIRS]
    except PermissionError:
        return
        
    items.sort()
    for i, item in enumerate(items):
        path = os.path.join(startpath, item)
        is_last = (i == len(items) - 1)
        print(prefix + ("└── " if is_last else "├── ") + item)
        if os.path.isdir(path):
            print_tree(path, prefix + ("    " if is_last else "│   "))

print("СТРУКТУРА ПРОЕКТА:")
print(".")
print_tree('.')