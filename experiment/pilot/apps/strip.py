"""Remove comments from Python source without executing it (tokenize only)."""
import io
import tokenize


def strip_comments(src: str):
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type != tokenize.COMMENT]
        out = tokenize.untokenize(toks)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None
    lines = [ln.rstrip() for ln in out.splitlines()]
    cleaned = []
    for ln in lines:
        if ln.strip() == "" and (not cleaned or cleaned[-1].strip() == ""):
            continue
        cleaned.append(ln)
    return "\n".join(cleaned).strip() + "\n"
