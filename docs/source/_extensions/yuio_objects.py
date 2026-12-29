import inspect
import sys

from sphinx.addnodes import desc_annotation, desc_sig_keyword, desc_sig_space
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


def _has_marker(cls: object, marker: str) -> bool:
    return inspect.isclass(cls) and marker in vars(cls)


def _hide_internal_constructor(
    app, what, name, obj, options, signature, return_annotation
):
    if _has_marker(obj, "__yuio_internal_init__"):
        return "", return_annotation
    return None


def _annotate_sealed_class(app, domain, objtype, content):
    if (domain, objtype) != ("py", "class"):
        return
    *signatures, _ = content.parent.children
    for signature in signatures:
        cls = sys.modules.get(signature.get("module"))
        for name in signature.get("fullname", "").split("."):
            cls = getattr(cls, name, None)
        if _has_marker(cls, "__yuio_sealed__"):
            prefix = signature.next_node(desc_annotation)
            prefix[:0] = [desc_sig_keyword("", "sealed"), desc_sig_space()]


def setup(app: Sphinx):
    app.connect("autodoc-process-signature", _hide_internal_constructor)
    app.connect("autodoc-process-signature", _hide_private_parameters)
    app.connect("object-description-transform", _annotate_sealed_class)

    return {
        "version": "1.0.0",
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
