"""Markdown and formatting for the manuscript editor."""
from __future__ import annotations

import html
import re
from itertools import pairwise

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QAction, QFont, QKeySequence, QTextCharFormat, QTextCursor, QTextFormat, QTextListFormat
from PySide6.QtWidgets import QComboBox, QTextEdit, QToolBar

from .config import parse_sections

STYLE_SIZE = QTextFormat.Property.FontSizeAdjustment
LIST_STYLE = QTextListFormat.Style
BOLD = QFont.Weight.Bold
REGULAR = QFont.Weight.Normal
STRUCTURAL_LINE = re.compile(r"^\s*(?:[#>]|(?:[-+*]|[0-9]+[.)])\s|(?:`{3,}|~{3,}))|^(?: {4}|\t)")
MARKDOWN_PUNCTUATION = re.compile(r"([\\`*_\[\]#|~])")
LIST_STYLES = (None, LIST_STYLE.ListDisc, LIST_STYLE.ListDecimal)
HEADING_SIZES = (0, 3, 2, 1, 1, 1, 1)


def blocks(document):
    block = document.begin()
    while block.isValid():
        yield block
        block = block.next()


def sections(document) -> list[tuple[str, int]]:
    result = []
    for block in blocks(document):
        if block.blockFormat().headingLevel():
            title = block.text().strip() or f"Seksjon {len(result) + 1}"
            result.append((title, block.blockNumber()))
    return result


def markdown_source(text: str) -> str:
    # Older manuscripts treated every source line as a reading line and allowed #Overskrift.
    if re.search(r"(?m)^\s*(?:`{3,}|~{3,})", text):
        return text
    lines = text.splitlines()
    for title, index in parse_sections(text):
        line = lines[index].lstrip()
        marks = len(line) - len(line.lstrip("#"))
        if marks <= 6 and (not line[marks:].strip() or not line[marks].isspace()):
            lines[index] = f"{'#' * marks} {title}"
    for index, (line, following) in enumerate(pairwise(lines)):
        if (line.strip() and following.strip() and not line.endswith(("  ", "\\"))
                and not STRUCTURAL_LINE.match(line) and not STRUCTURAL_LINE.match(following)):
            lines[index] = line.rstrip() + "  "
    return "\n".join(lines)


def inline_markdown(block) -> str | None:
    parts = []
    document = block.document()
    it = block.begin()
    while not it.atEnd():
        fragment = it.fragment()
        text = fragment.text()
        fmt = fragment.charFormat()
        if fmt.isAnchor() or fmt.isImageFormat() or fmt.fontFixedPitch():
            return None
        styles = []
        if fmt.fontStrikeOut():
            styles.append(("~~", "s"))
        if fmt.fontItalic():
            styles.append(("*", "em"))
        if fmt.fontWeight() >= BOLD:
            styles.append(("**", "strong"))
        start = fragment.position()
        end = start + fragment.length()
        # Delimiters are ambiguous inside words or where styled spans touch.
        left = document.characterAt(start - 1) if start > block.position() else " "
        right = document.characterAt(end) if end < block.position() + block.length() - 1 else " "
        plain = MARKDOWN_PUNCTUATION.sub(r"\\\1", html.escape(text, quote=False)).replace("\xa0", "&nbsp;")
        if styles and text == text.strip() and left.isspace() and right.isspace():
            for marker, _ in styles:
                plain = f"{marker}{plain}{marker}"
        elif styles:
            # Qt's HTML importer drops spaces at the edges of an inline tag.
            plain = re.sub(r"^ +| +$", lambda match: "&nbsp;" * len(match[0]), plain)
            for _, tag in styles:
                plain = f"<{tag}>{plain}</{tag}>"
        elif start == block.position():
            plain = re.sub(r"^ +", lambda match: "&nbsp;" * len(match[0]), plain)
        parts.append(plain)
        it += 1
    return "".join(parts).replace("\u2028", "  \n")


def to_markdown(document) -> str:
    if document.isEmpty():
        return ""
    # Keep the native writer for Markdown structures outside the toolbar, such as code and tables.
    if document.rootFrame().childFrames():
        return document.toMarkdown()
    lines = []
    previous = ""
    for block in blocks(document):
        fmt = block.blockFormat()
        if fmt.hasProperty(QTextFormat.Property.BlockCodeLanguage) or fmt.hasProperty(
            QTextFormat.Property.BlockQuoteLevel
        ):
            return document.toMarkdown()
        level = fmt.headingLevel()
        group = block.textList()
        text = inline_markdown(block)
        if text is None:
            return document.toMarkdown()
        kind = "paragraph"
        if level:
            text = f"{'#' * level} {text}"
            kind = "heading"
        elif group is not None:
            indent = "  " * (group.format().indent() - 1)
            marker = f"{group.itemNumber(block) + group.format().start()}." if group.format().style() in (
                LIST_STYLE.ListDecimal, LIST_STYLE.ListLowerAlpha, LIST_STYLE.ListUpperAlpha,
                LIST_STYLE.ListLowerRoman, LIST_STYLE.ListUpperRoman,
            ) else "-"
            text = f"{indent}{marker} {text}"
            kind = "list"
        else:
            # A typed list marker or horizontal rule remains literal until formatted.
            text = re.sub(r"^(\d*)([.+)=\-])(?=\s|\2|$)", r"\1\\\2", text)
        if kind == previous == "paragraph" and text and lines[-1]:
            if fmt.topMargin():
                lines.append("")
            else:
                lines[-1] += "  "
        elif lines and kind != previous and lines[-1]:
            lines.append("")
        lines.append(text)
        previous = kind
    return "\n".join(lines).rstrip() + "\n"


class ManuscriptEditor(QTextEdit):
    def __init__(self):
        super().__init__()
        font = self.font()
        font.setPointSize(12)
        self.document().setDefaultFont(font)
        self.setAcceptRichText(False)
        self.setPlaceholderText("Skriv eller lim inn manuset her.")

    def load_markdown(self, text: str):
        self.setMarkdown(markdown_source(text))
        for block in blocks(self.document()):
            if not block.blockFormat().headingLevel():
                continue
            # Qt's automatic heading weight is presentation, not explicit bold in the manuscript.
            it = block.begin()
            while not it.atEnd():
                fragment = it.fragment()
                it += 1
                if fragment.charFormat().hasProperty(STYLE_SIZE):
                    cursor = QTextCursor(self.document())
                    cursor.setPosition(fragment.position())
                    cursor.setPosition(fragment.position() + fragment.length(), QTextCursor.MoveMode.KeepAnchor)
                    char = QTextCharFormat()
                    char.setFontWeight(REGULAR)
                    cursor.mergeCharFormat(char)
            self._style_heading(block, block.blockFormat().headingLevel())
        self.document().clearUndoRedoStacks()

    def selected_blocks(self):
        cursor = self.textCursor()
        last_position = max(cursor.selectionStart(), cursor.selectionEnd() - 1)
        return range(self.document().findBlock(cursor.selectionStart()).blockNumber(),
                     self.document().findBlock(last_position).blockNumber() + 1)

    @staticmethod
    def _style_heading(block, level):
        cursor = QTextCursor(block)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        fmt = QTextCharFormat()
        fmt.setProperty(STYLE_SIZE, HEADING_SIZES[level])
        cursor.mergeCharFormat(fmt)
        cursor.mergeBlockCharFormat(fmt)

    def set_heading(self, level):
        cursor = self.textCursor()
        cursor.beginEditBlock()
        for index in self.selected_blocks():
            block = self.document().findBlockByNumber(index)
            if group := block.textList():
                group.remove(block)
            paragraph = QTextCursor(block)
            fmt = block.blockFormat()
            fmt.setHeadingLevel(level)
            fmt.setIndent(0)
            fmt.setTopMargin(8 if level else 0)
            fmt.setBottomMargin(4)
            paragraph.setBlockFormat(fmt)
            self._style_heading(block, level)
        cursor.endEditBlock()
        self.setTextCursor(cursor)
        self._style_heading_typing(level)

    def _style_heading_typing(self, level):
        if not self.textCursor().hasSelection():
            char = QTextCharFormat()
            char.setProperty(STYLE_SIZE, HEADING_SIZES[level])
            self.mergeCurrentCharFormat(char)

    def set_list_style(self, style):
        cursor = self.textCursor()
        cursor.beginEditBlock()
        if style is not None:
            self.set_heading(0)
            fmt = QTextListFormat()
            fmt.setStyle(style)
            cursor.createList(fmt)
        else:
            for index in self.selected_blocks():
                block = self.document().findBlockByNumber(index)
                if group := block.textList():
                    group.remove(block)
        cursor.endEditBlock()
        self.setTextCursor(cursor)

    def clear_formatting(self):
        cursor = self.textCursor()
        cursor.beginEditBlock()
        self.set_heading(0)
        self.setCurrentCharFormat(QTextCharFormat())
        cursor.endEditBlock()

    def keyPressEvent(self, event):
        cursor = self.textCursor()
        end_of_heading = (cursor.blockFormat().headingLevel() and cursor.atBlockEnd()
                          and not cursor.hasSelection() and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                          and not event.modifiers())
        if end_of_heading:
            cursor.beginEditBlock()
        super().keyPressEvent(event)
        if end_of_heading:
            self.clear_formatting()
            cursor.endEditBlock()


class FormattingToolbar(QToolBar):
    def __init__(self, editor, parent):
        super().__init__("Formatering", parent)
        self.setMovable(False)
        self.editor = editor
        self.heading = QComboBox(self)
        self.heading.setAccessibleName("Tekststil")
        self.heading.addItems(["Vanlig tekst", "Overskrift 1", "Overskrift 2"])
        self.heading.activated.connect(lambda index: self.apply(editor.set_heading, index))
        self.addWidget(self.heading)

        self.lists = QComboBox(self)
        self.lists.setAccessibleName("Listestil")
        self.lists.addItems(["Ingen liste", "Punktliste", "Nummerert liste"])
        self.lists.activated.connect(lambda index: self.apply(editor.set_list_style, LIST_STYLES[index]))
        self.addWidget(self.lists)
        self.addSeparator()

        self.bold = self.mark("B", "Fet", "Ctrl+B", lambda fmt, on: fmt.setFontWeight(BOLD if on else REGULAR))
        self.italic = self.mark("I", "Kursiv", "Ctrl+I", QTextCharFormat.setFontItalic)
        self.strike = self.mark("S", "Gjennomstreking", None, QTextCharFormat.setFontStrikeOut)
        self.addSeparator()
        self.addAction("Fjern formatering", lambda: self.apply(editor.clear_formatting))
        editor.currentCharFormatChanged.connect(self.sync)
        editor.cursorPositionChanged.connect(self.sync)
        self.sync()

    def mark(self, label, name, shortcut, setter):
        action = QAction(label, self, checkable=True)
        action.setToolTip(name)
        action.setFont(self.action_font(setter))
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))

        def apply_mark(on):
            fmt = QTextCharFormat()
            setter(fmt, on)
            self.apply(self.editor.mergeCurrentCharFormat, fmt)

        action.triggered.connect(apply_mark)
        self.addAction(action)
        self.widgetForAction(action).setAccessibleName(name)
        return action

    def action_font(self, setter):
        fmt = QTextCharFormat()
        fmt.setFont(self.font())
        setter(fmt, True)
        return fmt.font()

    def apply(self, setter, *args):
        setter(*args)
        self.editor.setFocus()
        self.sync()

    def sync(self):
        cursor = self.editor.textCursor()
        group = cursor.currentList()
        style = group.format().style() if group is not None else None
        index = LIST_STYLES.index(style) if style in LIST_STYLES else 1
        with QSignalBlocker(self.heading), QSignalBlocker(self.lists):
            self.heading.setCurrentIndex(min(2, cursor.blockFormat().headingLevel()))
            self.lists.setCurrentIndex(index)
        fmt = self.editor.currentCharFormat()
        self.bold.setChecked(fmt.fontWeight() >= BOLD)
        self.italic.setChecked(fmt.fontItalic())
        self.strike.setChecked(fmt.fontStrikeOut())
