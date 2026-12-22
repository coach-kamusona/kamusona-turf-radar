"""Music parser: newest first, retains statuses and discipline."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class Run:
    rank: int | None
    status: str
    discipline: str
    year_marker: str | None = None

TOKEN = re.compile(r"\((\d{2,4})\)|([1-9]\d*|0|D|A|T|R|P|J|F)([amphsc])", re.I)
STATUS = {"D":"dq","A":"stopped","T":"fall","R":"unknown","P":"unknown","J":"unknown","F":"fall","0":"unplaced"}

def parse_music(value):
    if not value:
        return [], []
    raw = str(value).strip()
    runs, unknown, end, year = [], [], 0, None
    for m in TOKEN.finditer(raw):
        gap = raw[end:m.start()].strip(" ,;/-\t")
        if gap:
            unknown.append(gap)
        end = m.end()
        if m.group(1):
            year = m.group(1)
            continue
        token = m.group(2).upper()
        runs.append(Run(int(token) if token.isdigit() and token!="0" else None,
                        "ranked" if token.isdigit() and token!="0" else STATUS[token],
                        m.group(3).lower(), year))
    gap = raw[end:].strip(" ,;/-\t")
    if gap:
        unknown.append(gap)
    return runs, unknown
