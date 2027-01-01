"""Extract bounded linker symbol identifiers, never raw log lines or paths."""
import re

IDENT=re.compile(r"[A-Za-z_.$][A-Za-z0-9_.$@-]{0,239}\Z")
SECRET=re.compile(r"(?i)(?:gh[pousr]_|github_pat_|sk-|AKIA[0-9A-Z]{12})")
HEADER=re.compile(r"^\s*(?:ld(?:\.lld)?:\s*(?:error:\s*)?)?Undefined symbols for architecture [A-Za-z0-9_]+:\s*$",re.I)
QUOTED=re.compile(r'^\s*"([^"\r\n]+)",\s*referenced from:\s*$')
INLINE=re.compile(r"^\s*(?:ld(?:\.lld)?:\s*(?:error:\s*)?|(?:[^:\s]+:\d+:\d+:\s*)?)undefined symbol:\s*([^\s]+)\s*$",re.I)

def extract(lines):
    """Return unique safe identifiers in source order, plus overflow count."""
    found=[];seen=set();in_block=False;overflow=0
    for line in lines:
        line=re.sub(r"\x1b\[[0-9;]*[A-Za-z]","",line.rstrip("\r\n"))
        if HEADER.fullmatch(line):
            in_block=True
            continue
        m=QUOTED.fullmatch(line) if in_block else None
        if not m:m=INLINE.fullmatch(line)
        if not m:
            if in_block and line and not line[0].isspace():in_block=False
            continue
        symbol=m.group(1)
        if not IDENT.fullmatch(symbol) or SECRET.search(symbol) or symbol in seen:continue
        # Bound memory even for a malformed or enormous log.
        if len(seen)>=4096:
            overflow+=1
            continue
        seen.add(symbol)
        if len(found)<40:found.append(symbol)
        else:overflow+=1
    return found,overflow

def report(lines,emit=print,stage="captured"):
    symbols,overflow=extract(lines)
    if not symbols and not overflow:return False
    if stage not in ("kernel","bootstrap","captured"):stage="captured"
    emit("XNU_LINK_LOG_STAGE="+stage)
    emit("XNU_UNDEFINED_SYMBOL_COUNT="+str(len(symbols)+overflow))
    for symbol in symbols:emit("XNU_UNDEFINED_SYMBOL="+symbol)
    if overflow:emit("XNU_UNDEFINED_SYMBOLS_OMITTED="+str(overflow))
    return True
