"""file_index.py
Comprehensive file indexing system for FRIDAY to search and access
all files on the PC via chatbot commands.
"""

import os
import json
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class FileIndexer:
    """Builds and maintains a comprehensive index of files on the PC."""

    def __init__(self, cache_file: str = "file_index_cache.json"):
        self.cache_file = cache_file
        self.file_index: Dict[str, List[str]] = {}
        self.last_index_time: Optional[datetime] = None
        self.indexing_lock = threading.Lock()
        self.indexed_drives = []
        self._load_cache()

    def _get_drive_letters(self) -> List[str]:
        """Get all available drive letters on Windows."""
        drives = []
        for drive_letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            path = f"{drive_letter}:\\"
            if os.path.exists(path):
                drives.append(path)
        return drives

    def _get_common_search_paths(self) -> List[str]:
        """Return list of common paths to search across all drives."""
        home = os.path.expanduser("~")
        paths = [
            home,  # User home directory
            os.path.join(home, "Desktop"),
            os.path.join(home, "Documents"),
            os.path.join(home, "Downloads"),
            os.path.join(home, "Pictures"),
            os.path.join(home, "Videos"),
            os.path.join(home, "Music"),
            os.path.join(home, "OneDrive"),
            "C:\\Program Files",
            "C:\\Program Files (x86)",
        ]

        # Add all drive roots
        paths.extend(self._get_drive_letters())

        return [p for p in paths if os.path.exists(p)]

    def _is_excluded_folder(self, path: str) -> bool:
        """Check if folder should be excluded from indexing."""
        excluded_patterns = {
            "$recycle.bin",
            "system volume information",
            "appdata",
            "programdata",
            "pagefile.sys",
            "hiberfil.sys",
            ".git",
            ".vscode",
            "node_modules",
            "__pycache__",
            "venv",
            "env",
            ".python",
            "thumbs.db",
        }

        path_lower = path.lower()
        folder_name = os.path.basename(path_lower)

        return any(pattern in path_lower for pattern in excluded_patterns)

    def build_index(self, max_depth: int = 5, include_extensions: Optional[List[str]] = None) -> Dict:
        """
        Build a comprehensive file index across the PC.
        Returns summary of indexing results.
        """
        with self.indexing_lock:
            self.file_index = {}
            summary = {
                "total_files": 0,
                "total_folders": 0,
                "files_by_extension": {},
                "files_by_folder": {},
                "errors": [],
            }

            search_paths = self._get_common_search_paths()

            for root_path in search_paths:
                try:
                    self._index_directory(
                        root_path,
                        current_depth=0,
                        max_depth=max_depth,
                        summary=summary,
                        include_extensions=include_extensions,
                    )
                except Exception as e:
                    summary["errors"].append(f"Error indexing {root_path}: {str(e)}")

            self.last_index_time = datetime.now()
            self._save_cache()

            return summary

    def _index_directory(
        self,
        root_path: str,
        current_depth: int,
        max_depth: int,
        summary: Dict,
        include_extensions: Optional[List[str]],
    ):
        """Recursively index a directory."""
        if current_depth > max_depth:
            return

        try:
            for entry in os.scandir(root_path):
                try:
                    if entry.is_file(follow_symlinks=False):
                        self._index_file(entry, summary, include_extensions)
                    elif entry.is_dir(follow_symlinks=False):
                        if not self._is_excluded_folder(entry.path):
                            summary["total_folders"] += 1
                            self._index_directory(
                                entry.path,
                                current_depth + 1,
                                max_depth,
                                summary,
                                include_extensions,
                            )
                except (PermissionError, OSError):
                    pass

        except (PermissionError, OSError):
            pass

    def _index_file(self, entry, summary: Dict, include_extensions: Optional[List[str]]):
        """Index a single file."""
        try:
            filename = entry.name
            filepath = entry.path
            _, ext = os.path.splitext(filename)
            ext = ext.lower() if ext else "no_extension"

            # Filter by extension if specified
            if include_extensions and ext not in include_extensions:
                return

            summary["total_files"] += 1

            # Index by filename
            if filename.lower() not in self.file_index:
                self.file_index[filename.lower()] = []
            self.file_index[filename.lower()].append(filepath)

            # Track by extension
            if ext not in summary["files_by_extension"]:
                summary["files_by_extension"][ext] = 0
            summary["files_by_extension"][ext] += 1

            # Track by folder
            folder = os.path.dirname(filepath)
            if folder not in summary["files_by_folder"]:
                summary["files_by_folder"][folder] = 0
            summary["files_by_folder"][folder] += 1

        except Exception:
            pass

    def search_file(self, filename: str) -> List[str]:
        """Search for a file by name. Returns list of full paths."""
        search_term = filename.lower().strip()
        matches = []

        # Exact match first
        if search_term in self.file_index:
            matches.extend(self.file_index[search_term])

        # Partial matches
        for name, paths in self.file_index.items():
            if search_term in name and name not in self.file_index:
                matches.extend(paths)

        return matches

    def search_by_extension(self, ext: str) -> List[str]:
        """Get all files with a specific extension."""
        ext_lower = ext.lower()
        if not ext_lower.startswith("."):
            ext_lower = f".{ext_lower}"

        results = []
        for filename, paths in self.file_index.items():
            if filename.endswith(ext_lower):
                results.extend(paths)

        return results

    def search_in_folder(self, folder_path: str) -> List[str]:
        """Get all files in a specific folder."""
        folder_norm = os.path.normcase(os.path.abspath(folder_path))
        results = []

        for paths in self.file_index.values():
            for filepath in paths:
                file_dir = os.path.dirname(os.path.normcase(os.path.abspath(filepath)))
                if file_dir == folder_norm or file_dir.startswith(folder_norm + os.sep):
                    results.append(filepath)

        return results

    def search_by_keyword(self, keyword: str, max_results: int = 50) -> List[str]:
        """Search for files containing keyword in filename."""
        keyword_lower = keyword.lower().strip()
        results = []
        count = 0

        for filename, paths in self.file_index.items():
            if keyword_lower in filename:
                results.extend(paths)
                count += len(paths)
                if count >= max_results:
                    break

        return results[:max_results]

    def get_folder_contents(self, folder_path: str) -> Dict:
        """Get structured contents of a folder."""
        try:
            contents = {"files": [], "folders": [], "total": 0}

            if not os.path.exists(folder_path):
                return contents

            for entry in os.listdir(folder_path):
                path = os.path.join(folder_path, entry)
                if os.path.isfile(path):
                    contents["files"].append(entry)
                elif os.path.isdir(path):
                    contents["folders"].append(entry)

            contents["total"] = len(contents["files"]) + len(contents["folders"])
            return contents

        except (PermissionError, OSError):
            return {"files": [], "folders": [], "total": 0}

    def _save_cache(self):
        """Save index to cache file."""
        try:
            cache_data = {
                "index": self.file_index,
                "last_index_time": self.last_index_time.isoformat() if self.last_index_time else None,
                "indexed_drives": self.indexed_drives,
            }
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(cache_data, f, indent=2)
        except Exception:
            pass

    def _load_cache(self):
        """Load index from cache file if available."""
        try:
            if os.path.exists(self.cache_file):
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    cache_data = json.load(f)
                    self.file_index = cache_data.get("index", {})
                    self.indexed_drives = cache_data.get("indexed_drives", [])
        except Exception:
            self.file_index = {}

    def get_index_stats(self) -> Dict:
        """Get statistics about the current index."""
        total_files = sum(len(paths) for paths in self.file_index.values())
        total_locations = len(self.file_index)

        extensions = {}
        for filename in self.file_index.keys():
            _, ext = os.path.splitext(filename)
            ext = ext.lower() if ext else "no_extension"
            extensions[ext] = extensions.get(ext, 0) + 1

        return {
            "total_unique_files": total_locations,
            "total_file_instances": total_files,
            "unique_extensions": len(extensions),
            "last_index_time": self.last_index_time.isoformat() if self.last_index_time else None,
        }


# Global indexer instance
_global_indexer: Optional[FileIndexer] = None


def get_file_indexer() -> FileIndexer:
    """Get or create global file indexer instance."""
    global _global_indexer
    if _global_indexer is None:
        _global_indexer = FileIndexer()
    return _global_indexer


def index_pc_files_async(callback=None) -> threading.Thread:
    """Build file index in background thread."""

    def index_worker():
        indexer = get_file_indexer()
        result = indexer.build_index(max_depth=4)
        if callback:
            callback(result)

    thread = threading.Thread(target=index_worker, daemon=True)
    thread.start()
    return thread


def search_file_everywhere(filename: str, max_results: int = 20) -> List[str]:
    """Search for a file across all accessible drives as a fallback.
    
    This is slower than index search but works without pre-built index.
    """
    search_term = filename.lower().strip()
    if not search_term:
        return []

    results = []
    indexer = get_file_indexer()
    drives = indexer._get_drive_letters()

    # Search each drive
    for drive in drives:
        try:
            for root, dirs, files in os.walk(drive):
                # Skip system folders
                if indexer._is_excluded_folder(root):
                    continue

                for file in files:
                    if search_term in file.lower():
                        filepath = os.path.join(root, file)
                        try:
                            if os.path.exists(filepath):
                                results.append(filepath)
                                if len(results) >= max_results:
                                    return results
                        except (OSError, PermissionError):
                            continue

        except (OSError, PermissionError):
            continue

    return results[:max_results]

