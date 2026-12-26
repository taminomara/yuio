from sphinx.application import Sphinx


def _split_parameters(params: str) -> list[str]:
    # Splits at commas outside brackets and string literals.
    parts: list[str] = []
    depth, quote, start, i = 0, "", 0, 0
    while i < len(params):
        c = params[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = ""
        elif c in "\"'":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and not depth:
            parts.append(params[start:i].strip())
            start = i + 1
        i += 1
    parts.append(params[start:].strip())
    return [part for part in parts if part]


def _hide_private_parameters(
    app, what, name, obj, options, signature, return_annotation
):
    if not signature:
        return None
    params = _split_parameters(signature[1:-1])
    public = [param for param in params if not param.lstrip("*").startswith("_")]
    if len(public) == len(params):
        return None
    if public and public[0] == "/":
        public.pop(0)
    if public and public[-1] == "*":
        public.pop()
    return f"({', '.join(public)})" if public else "", return_annotation


def setup(app: Sphinx):
    app.connect("autodoc-process-signature", _hide_private_parameters)

    return {
        "version": "1.0.0",
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
