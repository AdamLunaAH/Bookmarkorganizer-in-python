import argparse
import re
from urllib.parse import urlsplit

SHORT_2ND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu"}

BOOKMARK_RE = re.compile(r'<DT><A\b[^>]*>.*?</A>', re.IGNORECASE | re.DOTALL)
HREF_RE = re.compile(r'HREF="([^"]*)"', re.IGNORECASE)
ADD_DATE_RE = re.compile(r'ADD_DATE="(\d+)"', re.IGNORECASE)


def registrable_domain(href):
    parts = urlsplit(href)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        return scheme or "other"
    host = parts.netloc.lower()
    host = host.split("@")[-1]  # strip userinfo if present
    host = host.split(":")[0]   # strip port
    labels = [l for l in host.split(".") if l]
    if len(labels) <= 2:
        return host
    if labels[-2] in SHORT_2ND_LEVEL:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def sort_key(s):
    s = s.replace("%20", " ").replace("-", " ")
    return s.lower()


def main():
    parser = argparse.ArgumentParser(
        description="Pool every bookmark in one or more Netscape Bookmark File exports and re-split into one folder per domain."
    )
    parser.add_argument("src", nargs="+", help="Path(s) to source bookmark HTML file(s)")
    parser.add_argument("dst", help="Path to write the reorganized bookmarks HTML file")
    args = parser.parse_args()

    contents = []
    for path in args.src:
        with open(path, "r", encoding="utf-8") as f:
            contents.append(f.read())

    # Collect bookmarks from all files, deduplicating by URL
    all_bookmarks = []
    seen_hrefs = set()
    total_raw = 0

    for content in contents:
        bookmarks = BOOKMARK_RE.findall(content)
        total_raw += len(bookmarks)
        for tag in bookmarks:
            m = HREF_RE.search(tag)
            href = m.group(1).lower() if m else ""
            if href not in seen_hrefs:
                seen_hrefs.add(href)
                all_bookmarks.append(tag)

    duplicates_removed = total_raw - len(all_bookmarks)
    print(f"Found {total_raw} bookmarks across {len(args.src)} file(s), {duplicates_removed} duplicate(s) removed, {len(all_bookmarks)} unique")

    buckets = {}
    for tag in all_bookmarks:
        m = HREF_RE.search(tag)
        href = m.group(1) if m else ""
        domain = registrable_domain(href)
        buckets.setdefault(domain, []).append(tag)

    for domain in buckets:
        buckets[domain].sort(key=lambda tag: sort_key(m.group(1) if (m := HREF_RE.search(tag)) else ""))
        # buckets[domain].sort(key=lambda tag: sort_key(HREF_RE.search(tag).group(1)))


    sorted_domains = sorted(buckets.keys(), key=sort_key)

    # Use the first file for the output header and toolbar folder attributes
    first_content = contents[0]
    header_end = first_content.index("<DL><p>") + len("<DL><p>")
    header = first_content[:header_end]

    # Search all source files for the toolbar folder; use the first match found
    fav_bar_h3_match = None
    for content in contents:
        fav_bar_h3_match = re.search(
            r'<DT><H3\b([^>]*?)PERSONAL_TOOLBAR_FOLDER="true"([^>]*)>([^<]*)</H3>',
            content, re.IGNORECASE)
        if fav_bar_h3_match:
            break

    fav_bar_attrs = ""
    fav_bar_title = "Favourites bar"
    if fav_bar_h3_match:
        fav_bar_attrs = (fav_bar_h3_match.group(1) + 'PERSONAL_TOOLBAR_FOLDER="true"' + fav_bar_h3_match.group(2)).strip()
        fav_bar_title = fav_bar_h3_match.group(3)

    lines = []
    lines.append(f'    <DT><H3 {fav_bar_attrs}>{fav_bar_title}</H3>')
    lines.append('    <DL><p>')

    for domain in sorted_domains:
        tags = buckets[domain]
        dates = [int(m.group(1)) for tag in tags if (m := ADD_DATE_RE.search(tag))]
        earliest = min(dates) if dates else 0
        lines.append(f'        <DT><H3 ADD_DATE="{earliest}" LAST_MODIFIED="{earliest}">{domain}</H3>')
        lines.append('        <DL><p>')
        for tag in tags:
            lines.append(f'            {tag}')
        lines.append('        </DL><p>')

    lines.append('    </DL><p>')
    lines.append('</DL><p>')

    output = header + "\n" + "\n".join(lines) + "\n"

    with open(args.dst, "w", encoding="utf-8") as f:
        f.write(output)

    print(f"Wrote {len(sorted_domains)} domain folders to {args.dst}")


if __name__ == "__main__":
    main()
