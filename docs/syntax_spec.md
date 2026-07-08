# MarkPresent — Custom Markdown Extensions Syntax Spec

This document defines an **EBNF-style grammar** for the MarkPresent compiler’s custom Markdown extensions. The extensions are intended to be used on top of standard Markdown, with the constructs below recognized by the compiler.

> **Notes**
> - Grammar is written in EBNF (Extended Backus–Naur Form).
> - Whitespace rules are specified where relevant.
> - `TEXT` represents any character except line break unless otherwise stated.
> - Terminals are case-sensitive.

---

## Lexical Conventions (Informal EBNF)

```ebnf
NEWLINE        = "\n" | "\r\n" ;
SP              = " " | "\t" ;
WS              = { SP } ;

TEXT           = ? any Unicode character except NEWLINE ? ;

INDENT         = { " " | "\t" } ;

// Identifier-like token for layout directive fields.
IDENT          = ( "a".."z" | "A".."Z" | "_" ) , { "a".."z" | "A".."Z" | "0".."9" | "_" | "-" } ;

// For inline values (e.g., layout tokens). Allows spaces if wrapped in quotes.
QUOTED_STRING  = '"' , { ? any char except '"' ? } , '"' ;
UNQUOTED_VALUE = { ? any char except NEWLINE and '::' ? } ;
VALUE          = QUOTED_STRING | UNQUOTED_VALUE ;

// Optional: used to select a code language.
LANG           = IDENT , { "a".."z" | "A".."Z" | "0".."9" | "_" | "-" | "." } ;
```

---

## High-Level Document Structure

A MarkPresent document is parsed into a sequence of slide blocks and other Markdown-compatible content.

```ebnf
document        = { WS } , { slide_divider | block } , { WS } ;

block           = speaker_note | layout_directive | code_block | other_markdown ;
```

- `other_markdown` is whatever your base Markdown parser supports (headings, paragraphs, lists, emphasis, etc.).
- The constructs below are the **custom extensions** MarkPresent recognizes.

---

## 1) Slide Dividers

### Syntax
A slide divider marks the start of a new slide.

```ebnf
slide_divider  = "---slide---" , NEWLINE ;
```

### Placement rule (recommended)
- Treat a `---slide---` line as a delimiter between slides.
- If it appears before any other content, it can start the first slide.

### Example
```markdown
# Slide 1 Title
Some content.

---slide---
# Slide 2 Title
More content.
```

---

## 2) Speaker Notes

### Syntax
Speaker notes are associated with the current slide.

```ebnf
speaker_note   = "??note" , NEWLINE , note_body ;

note_body      = { note_line } ;

note_line      = !("---slide---" | "::layout:" | "```" | "??note") , TEXT , NEWLINE ;
```

#### Interpretation (recommended)
- A `??note` block applies to the **most recently started slide** (i.e., the current slide context).
- The note body ends when one of these occurs:
  - another `---slide---` slide divider
  - a layout directive `::layout:`
  - a code block start (``` with language tag, see below)
  - another `??note`
  - end of file

### Example
```markdown
# My Slide
This is visible content.

??note
Remember to emphasize the second bullet.
Also mention Q&A.
```

---

## 3) Layout Directives

### Syntax
A layout directive specifies a mapping of slide regions (e.g., title/body) to content.

```ebnf
layout_directive = "::layout:" , layout_key , ":" , layout_spec , "::" , NEWLINE ;

layout_key     = "title-content" ;

// layout_spec describes how to map content regions.
// Exact semantics are up to your implementation, but the grammar constrains the syntax.
layout_spec    = region_assignment , { ";" , region_assignment } ;

region_assignment = region_name , "=" , region_source ;

region_name    = IDENT ;
region_source  = VALUE ;
```

#### Example interpretation (recommended)
- `layout_key` selects the layout template.
- `layout_spec` supplies region sources (e.g., "first_heading", "rest_of_paragraphs", etc.).

### Example
```markdown
::layout:title-content::

# Slide Title
Body paragraph 1.
Body paragraph 2.
```

#### Another example with explicit mapping
```markdown
::layout:title-content:title=first_heading;content=all_paragraphs::

# Welcome
This slide uses a mapping layout.
```

> If your implementation does not support `layout_spec` mappings yet, you can simplify `layout_directive` to only allow the `::layout:title-content::` form.

---

## 4) Code Blocks with Language Tags

### Syntax
MarkPresent supports fenced code blocks with a language tag.

```ebnf
code_block     = fence_lang , NEWLINE , code_body , fence_end , NEWLINE ;

fence_lang     = "```" , LANG ;

fence_end      = "```" ;

code_body      = { code_line } ;
code_line      = { ? any char except the sequence "```" on its line ? } , NEWLINE
                | { TEXT } ;
```

#### Interpretation (recommended)
- The code block’s language is extracted from `LANG`.
- The content inside is treated literally (no inline Markdown processing).

### Example
```markdown
```python
def hello(name):
    print(f"Hello {name}")
```
```

---

## Examples: Combined Constructs

```markdown
# Agenda
- Intro
- Demo

??note
Keep it short. Say "we'll jump into the demo next".

---slide---
::layout:title-content:title=first_heading;content=all_paragraphs::
# Demo Slide
Here is the key idea.

```js
console.log('Hello slides');
```
```

---

## Appendix: Suggested Parsing Strategy (Optional)

While this spec is grammar-focused, a practical approach is:

1. Tokenize by lines.
2. Detect high-priority constructs first:
   - `---slide---`
   - `??note` blocks
   - `::layout:` directives
   - fenced code blocks starting with ```LANG
3. For all other lines, forward to your base Markdown renderer.

