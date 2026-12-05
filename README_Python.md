# reorganize_bookmarks.py

Takes a browser bookmarks export (Netscape Bookmark File format) and rebuilds it so every bookmark is grouped into one folder per website, instead of scattered across old folders.

## What it does

1. Pools **every** bookmark in the file together, no matter which old folder it lived in (toolbar root, subfolders, nested subfolders, etc). All old folders are discarded.
2. Groups the pooled bookmarks by domain (`wikipedia.com`, `youtube.com`, ...), merging subdomains like `www.` and `m.` into the same folder.
3. Creates one new folder per domain, sorted alphabetically.
4. Sorts the bookmarks inside each domain folder alphabetically by URL.
5. Wraps all the new domain folders inside a single "Favourites bar" folder, so the result still shows up on the browser's bookmarks toolbar.

Nothing about a bookmark itself is changed — its link, title, icon, and add date are copied verbatim. Only the folder it sits in and its position changes.

## How it works

- **Extraction**: bookmark entries are matched with a regex (`<DT><A ...>...</A>`), not a full HTML parser, because the Netscape Bookmark format isn't well-formed HTML (unclosed tags, etc). This also has the side effect of ignoring all old `<H3>` folder headers, since only the `<A>` link tags are pulled out.
- **Domain grouping**: each bookmark's `HREF` is parsed with `urllib.parse.urlsplit`. The hostname's last two labels become the domain key (e.g. `sub.example.com` → `example.com`), or the last three if the second-to-last label is a common short one like `co`/`com`/`org` (so `example.co.uk` doesn't get collapsed to `co.uk`). Links with a non-http(s) scheme (`file://`, `edge://`, etc.) are grouped by scheme name instead, since they have no meaningful hostname.
- **Sorting**: URLs can't contain real spaces, so links with `%20` or `-` standing in for a space would otherwise sort oddly. The sort key treats both `%20` and `-` as a literal space (and lowercases everything) purely for ordering purposes — the actual link text written to the output is untouched.
- **New folder timestamps**: each new domain folder gets `ADD_DATE`/`LAST_MODIFIED` set to the earliest `ADD_DATE` among the bookmarks inside it.
- **Toolbar folder**: the script looks for the original folder marked `PERSONAL_TOOLBAR_FOLDER="true"` and reuses its title/timestamps for the new wrapping folder, so the toolbar behavior is preserved on import.

## How to use it

Requires Python 3 (no extra packages needed).

```powershell
python reorganize_bookmarks.py <input1.html> [input2.html ...] <output.html>
```

Examples:

```powershell
python reorganize_bookmarks.py favourites_18_07_2026.html favourites_fixed.html
python reorganize_bookmarks.py chrome_bookmarks.html firefox_bookmarks.html merged_fixed.html
```

- `<input(s).html>` — one or more bookmarks exports (all left untouched). When multiple files are given, bookmarks from all files are pooled together and duplicates (matched by URL) are removed — the first occurrence is kept.
- `<output.html>` — where the reorganized bookmarks are written (created/overwritten). Must be the last argument.

Then import `<output.html>` into your browser (e.g. Firefox: Bookmarks → Manage Bookmarks → Import and Backup → Import Bookmarks from HTML).

The script prints how many bookmarks it found, how many duplicates were removed, and how many domain folders it wrote.
