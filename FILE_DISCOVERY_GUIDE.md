# FRIDAY File Discovery System - Command Guide

## Overview
Your FRIDAY assistant now has comprehensive access to all files on your PC through an intelligent file indexing system. You can search, locate, and open files using natural language commands.

## Available Commands

### Indexing & Management

#### `index all files` / `build file index` / `scan all files` / `index pc files`
**Purpose**: Start a background scan of your entire PC to build a searchable index of all files.
**Usage**: "index all files"
**Response**: Confirmation that indexing has started (runs in background)

#### `file index stats` / `show index stats` / `how many files indexed`
**Purpose**: Get statistics about the current file index.
**Usage**: "show index stats"
**Response**: Shows total unique files, file instances, unique extensions, and last index time

#### `show drives` / `list all drives` / `available drives`
**Purpose**: Display all accessible drives on your PC.
**Usage**: "show drives"
**Response**: List of available drives (e.g., C:\, D:\, E:\, etc.)

---

### Searching for Files

#### `find file [filename]` / `search for file [filename]`
**Purpose**: Search for a specific file across your entire PC.
**Usage**: 
- "find file report.pdf"
- "search for file my_document"
- "find file invoice"

**Response**: List of matching files with their full paths (shows first 5 results if more than 5 exist)

#### `find all [extension] files`
**Purpose**: Find all files of a specific type.
**Usage**:
- "find all pdf files"
- "find all txt files"
- "find all mp4 files"
- "find all xlsx files"

**Response**: List of all matching files with that extension (shows first 10)

---

### Accessing Folders

#### `list folder [path]` / `show contents of [path]`
**Purpose**: Display all files and subfolders in a specific directory.
**Usage**:
- "list folder C:\Users\Faazil\Documents"
- "show contents of D:\Projects"
- "list folder C:\Program Files"

**Response**: Shows files and subfolders with counts

#### `open file [filename]`
**Purpose**: Open a file by name from anywhere on your PC.
**Usage**:
- "open file notes.docx"
- "open file presentation.pptx"
- "open file movie.mp4"

**Response**: Opens the first matching file with the default application

---

## Features

✅ **Automatic Indexing**: File index runs automatically in the background when you first use file discovery commands
✅ **Smart Search**: Finds exact matches first, then partial matches
✅ **Multi-Drive Support**: Searches across all connected drives
✅ **Extension Filtering**: Quickly find all files of a specific type
✅ **Cached Index**: Index is saved locally for fast subsequent searches
✅ **Safe Search**: Excludes system folders and protected directories

---

## Search Locations

The file indexer automatically searches in these common locations:
- Your user home directory
- Desktop, Documents, Downloads
- Pictures, Videos, Music folders
- OneDrive synced folders
- Program Files and Program Files (x86)
- All drive roots (C:\, D:\, E:\, etc.)

---

## Tips for Best Results

1. **Initial Setup**: Use "index all files" on first use to build a complete index
2. **Partial Searches**: You don't need exact filenames - "find file report" will find "2024_report_final.pdf"
3. **Extensions**: Use "find all pdf files" instead of searching by filename for file type searches
4. **Quick Open**: Use "open file [name]" to quickly open any file without navigating folders
5. **Real-time Updates**: The index is cached, so newly created files may take time to appear. You can rebuild the index with "index all files"

---

## Integration with Chatbot

All file discovery commands work seamlessly with your chatbot interface. Type or speak any of the commands above, and FRIDAY will:
1. Search through the indexed files
2. Return results with full paths
3. Open files when requested
4. Provide folder contents in a readable format

### Example Conversations

**User**: "Find file vacation photos"
**FRIDAY**: "Found 3 file(s): • vacation_photos.zip - C:\Users\Faazil\Pictures\vacation_photos.zip ..."

**User**: "find all mp4 files"
**FRIDAY**: "Found 12 mp4 file(s) (showing first 10): • movie1.mp4 • vacation.mp4 ..."

**User**: "open file budget"
**FRIDAY**: "Opening: 2024_budget.xlsx"

---

## Troubleshooting

### Files Not Appearing in Search Results
- Run "index all files" to rebuild the index
- Make sure you have permission to access the folder containing the file
- Try a different search term or extension

### Indexing Takes Too Long
- The first index scan may take a few minutes depending on PC size
- Subsequent searches will be instant using the cached index
- Run during idle time for background completion

### Can't Open a Found File
- The file may be in use by another application
- You may not have permission to open that file type
- Try specifying the full path directly

---

## Under the Hood

The file indexing system includes:
- **file_index.py**: Core indexing engine
- **Automatic Caching**: Index saved to `file_index_cache.json`
- **Background Threads**: Indexing runs without blocking your interface
- **Smart Exclusions**: System files and unnecessary folders are skipped

Enjoy easy access to all your files through FRIDAY!
