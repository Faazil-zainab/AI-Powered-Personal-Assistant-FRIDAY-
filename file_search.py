"""file_search.py
Offline local file and text search helpers for FRIDAY.
"""

import os


def find_files(root_dir: str, name_contains: str):
    """Return list of file paths containing a keyword in filename."""
    matches = []
    keyword = name_contains.lower().strip()

    if not keyword or not os.path.isdir(root_dir):
        return matches

    for current_root, _dirs, files in os.walk(root_dir):
        for filename in files:
            if keyword in filename.lower():
                matches.append(os.path.join(current_root, filename))

    return matches


def find_first_file(filename: str, search_roots=None):
    """Find first matching file by exact or partial filename."""
    target = (filename or "").strip().lower()
    if not target:
        return None

    if not search_roots:
        user_home = os.path.expanduser("~")
        search_roots = [os.getcwd(), user_home]

    for root in search_roots:
        if not root or not os.path.isdir(root):
            continue

        exact_matches = []
        partial_matches = []

        for current_root, _dirs, files in os.walk(root):
            for file_name in files:
                lower_name = file_name.lower()
                full_path = os.path.join(current_root, file_name)

                if lower_name == target:
                    exact_matches.append(full_path)
                elif target in lower_name:
                    partial_matches.append(full_path)

        if exact_matches:
            return exact_matches[0]
        if partial_matches:
            return partial_matches[0]

    return None


def open_file_by_name(filename: str, search_roots=None):
    """Open first matching file by name and return (opened, message)."""
    found_path = find_first_file(filename, search_roots=search_roots)
    if not found_path:
        return False, f"I could not find a file named {filename}."

    try:
        os.startfile(found_path)
        return True, f"Opening file: {os.path.basename(found_path)}"
    except OSError:
        return False, "I found the file but could not open it."


def find_text_in_files(root_dir: str, text: str, extensions=None):
    """Return files where text appears. Optionally filter by extensions."""
    matches = []
    query = text.lower().strip()

    if not query or not os.path.isdir(root_dir):
        return matches

    allowed_exts = None
    if extensions:
        allowed_exts = {ext.lower() for ext in extensions}

    for current_root, _dirs, files in os.walk(root_dir):
        for filename in files:
            full_path = os.path.join(current_root, filename)

            if allowed_exts:
                _, ext = os.path.splitext(filename)
                if ext.lower() not in allowed_exts:
                    continue

            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as file:
                    content = file.read().lower()
                    if query in content:
                        matches.append(full_path)
            except OSError:
                continue

    return matches
