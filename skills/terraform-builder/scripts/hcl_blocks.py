"""Reads the block structure of .tf files without external libraries.

Does not interpret expressions: it only finds where each block starts and ends, respecting quoted text,
interpolations, heredocs and comments. Used by the other scripts.
"""
import re
from dataclasses import dataclass, field

IDENT = re.compile(r"[^\W\d][\w-]*")
HEREDOC = re.compile(r"<<-?([^\W\d][\w-]*)[^\S\n]*\n")


class HclError(ValueError):
    pass


@dataclass
class Item:
    kind: str                 # "block" or "attr"
    name: str                 # block type or argument name
    labels: list = field(default_factory=list)
    body: str = ""            # block content, or the argument expression
    core: str = ""            # the block text, without surrounding comments
    chunk: str = ""           # the block with the comments that go with it


def _fail(text, pos, message):
    raise HclError(f"line {text.count(chr(10), 0, pos) + 1}: {message}")


def _skip_string(text, pos):
    start, pos = pos, pos + 1
    while pos < len(text):
        char = text[pos]
        if char == "\\":
            pos += 2
        elif char == '"':
            return pos + 1
        elif text[pos:pos + 3] in ("$${", "%%{"):
            pos += 3
        elif text[pos:pos + 2] in ("${", "%{"):
            pos = _skip_bracket(text, pos + 1)
        elif char == "\n":
            break
        else:
            pos += 1
    _fail(text, start, "unclosed quote")


def _skip_comment(text, pos):
    """Returns the position after the comment, or the same position if there is none."""
    if text[pos] == "#" or text.startswith("//", pos):
        end = text.find("\n", pos)
        return len(text) if end < 0 else end
    if text.startswith("/*", pos):
        end = text.find("*/", pos + 2)
        if end < 0:
            _fail(text, pos, "unclosed comment")
        return end + 2
    return pos


def _skip_token(text, pos):
    after = _skip_comment(text, pos)
    if after != pos:
        return after
    if text[pos] == '"':
        return _skip_string(text, pos)
    heredoc = HEREDOC.match(text, pos)
    if heredoc:
        end = re.compile(rf"^[^\S\n]*{re.escape(heredoc[1])}[^\S\n]*$", re.M).search(text, heredoc.end())
        if not end:
            _fail(text, pos, f"unclosed heredoc {heredoc[1]}")
        return end.end()
    if text[pos] in "{[(":
        return _skip_bracket(text, pos)
    return pos + 1


def _skip_bracket(text, pos):
    start, close = pos, {"{": "}", "[": "]", "(": ")"}[text[pos]]
    pos += 1
    while pos < len(text):
        if text[pos] == close:
            return pos + 1
        if text[pos] in "}])":
            _fail(text, pos, f"unexpected '{text[pos]}'")
        pos = _skip_token(text, pos)
    _fail(text, start, f"unclosed '{text[start]}'")


def parse(text):
    """Lists the top-level blocks and arguments. The chunks together make up the whole text."""
    items, pos, chunk_start = [], 0, 0
    while True:
        while pos < len(text):
            after = pos + 1 if text[pos].isspace() else _skip_comment(text, pos)
            if after == pos:
                break
            pos = after
        if pos >= len(text):
            if items:
                items[-1].chunk += text[chunk_start:]
            return items

        ident = IDENT.match(text, pos)
        if not ident:
            _fail(text, pos, f"expected a block, found {text[pos]!r}")
        start, pos = pos, ident.end()
        item = Item("block", ident[0])
        while pos < len(text):
            if text[pos] in " \t":
                pos += 1
            elif text[pos] == '"':
                end = _skip_string(text, pos)
                item.labels.append(text[pos + 1:end - 1])
                pos = end
            elif text[pos] == "{":
                end = _skip_bracket(text, pos)
                item.body, pos = text[pos + 1:end - 1], end
                break
            elif text[pos] == "=" and not item.labels:
                item.kind, begin, pos = "attr", pos + 1, pos + 1
                while pos < len(text) and text[pos] != "\n":
                    pos = _skip_token(text, pos)
                item.body = text[begin:pos].strip()
                break
            elif IDENT.match(text, pos):
                label = IDENT.match(text, pos)
                item.labels.append(label[0])
                pos = label.end()
            else:
                _fail(text, pos, f"{text[pos]!r} unexpected after {ident[0]}")
        else:
            _fail(text, start, f"block {ident[0]} is incomplete")
        item.core = text[start:pos]
        while pos < len(text) and text[pos] != "\n":  # comment on the same line
            after = pos + 1 if text[pos].isspace() else _skip_comment(text, pos)
            if after == pos:
                _fail(text, pos, f"{text[pos]!r} unexpected after the block")
            pos = after
        pos = min(pos + 1, len(text))
        item.chunk, chunk_start = text[chunk_start:pos], pos
        items.append(item)


def read(path):
    """Reads a .tf file and returns (text with \\n, original line break)."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        raw = handle.read()
    return raw.replace("\r\n", "\n"), "\r\n" if "\r\n" in raw else "\n"


def tf_files(folder):
    """Regular .tf files. Override files are left out because Terraform treats them differently."""
    return sorted(p for p in folder.glob("*.tf")
                  if p.name != "override.tf" and not p.name.endswith("_override.tf"))
