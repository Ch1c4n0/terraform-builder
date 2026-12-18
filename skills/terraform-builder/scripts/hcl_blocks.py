"""Le a estrutura de blocos de arquivos .tf sem bibliotecas externas.

Nao interpreta expressoes: so encontra onde cada bloco comeca e termina, respeitando
textos entre aspas, interpolacoes, heredocs e comentarios. Usado pelos outros scripts.
"""
import re
from dataclasses import dataclass, field

IDENT = re.compile(r"[^\W\d][\w-]*")
HEREDOC = re.compile(r"<<-?([^\W\d][\w-]*)[^\S\n]*\n")


class HclError(ValueError):
    pass


@dataclass
class Item:
    kind: str                 # "block" ou "attr"
    name: str                 # tipo do bloco ou nome do argumento
    labels: list = field(default_factory=list)
    body: str = ""            # conteudo do bloco, ou a expressao do argumento
    core: str = ""            # o texto do bloco, sem comentarios em volta
    chunk: str = ""           # o bloco com os comentarios que o acompanham


def _fail(text, pos, message):
    raise HclError(f"linha {text.count(chr(10), 0, pos) + 1}: {message}")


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
    _fail(text, start, "aspas sem fechamento")


def _skip_comment(text, pos):
    """Devolve a posicao depois do comentario, ou a mesma posicao se nao houver um."""
    if text[pos] == "#" or text.startswith("//", pos):
        end = text.find("\n", pos)
        return len(text) if end < 0 else end
    if text.startswith("/*", pos):
        end = text.find("*/", pos + 2)
        if end < 0:
            _fail(text, pos, "comentario sem fechamento")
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
            _fail(text, pos, f"heredoc {heredoc[1]} sem fechamento")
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
            _fail(text, pos, f"'{text[pos]}' inesperado")
        pos = _skip_token(text, pos)
    _fail(text, start, f"'{text[start]}' sem fechamento")


def parse(text):
    """Lista os blocos e argumentos do primeiro nivel. Os chunks somados dao o texto inteiro."""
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
            _fail(text, pos, f"esperava um bloco, encontrei {text[pos]!r}")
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
                _fail(text, pos, f"{text[pos]!r} inesperado depois de {ident[0]}")
        else:
            _fail(text, start, f"bloco {ident[0]} incompleto")
        item.core = text[start:pos]
        while pos < len(text) and text[pos] != "\n":  # comentario na mesma linha
            after = pos + 1 if text[pos].isspace() else _skip_comment(text, pos)
            if after == pos:
                _fail(text, pos, f"{text[pos]!r} inesperado depois do bloco")
            pos = after
        pos = min(pos + 1, len(text))
        item.chunk, chunk_start = text[chunk_start:pos], pos
        items.append(item)


def read(path):
    """Le um .tf e devolve (texto com \\n, quebra de linha original)."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        raw = handle.read()
    return raw.replace("\r\n", "\n"), "\r\n" if "\r\n" in raw else "\n"


def tf_files(folder):
    """Arquivos .tf comuns. Os de override ficam de fora porque o Terraform os trata diferente."""
    return sorted(p for p in folder.glob("*.tf")
                  if p.name != "override.tf" and not p.name.endswith("_override.tf"))
