# Analysis JSON Contracts

One `{slug}_analysis.json` per document. All schemas share optional fields:

```json
{
  "document_type": "academic | report | whitepaper | policy | manual | chapter | general",
  "source_pdf": "",
  "title": "",
  "authors_or_org": "",
  "date_or_year": "",
  "language": "en",
  "extraction_notes": "",
  "key_figures": [
    {
      "id": "figure_2",
      "file": "analysis/images_foo/figure_2_page_008.png",
      "desc": "",
      "use_in_report": true,
      "reason": ""
    }
  ]
}
```

## Academic (`document_type: "academic"`)

```json
{
  "research_question": "",
  "method": {
    "data": "",
    "tools": [],
    "analysis_framework": ""
  },
  "findings": [],
  "limitations": [],
  "takeaway": ""
}
```

Legacy HTML-field variant (still valid for drafting):

```json
{
  "motivation": "<h3>...</h3><p>...</p>",
  "method": "<h3>...</h3><p>...</p>",
  "experiments": "<h3>...</h3><p>...</p>",
  "limitations": ["", ""],
  "research_inspiration": "<h3>...</h3><p>...</p>"
}
```

## Technical Report (`"report"`)

```json
{
  "audience": "",
  "problem_statement": "",
  "approach": "",
  "results": [],
  "recommendations": [],
  "limitations": []
}
```

## Whitepaper (`"whitepaper"`)

```json
{
  "product_or_topic": "",
  "claims": [],
  "architecture": "",
  "trade_offs": [],
  "intended_audience": "",
  "open_questions": []
}
```

## Policy Brief (`"policy"`)

```json
{
  "context": "",
  "stakeholders": [],
  "options": [],
  "recommended_action": "",
  "risks": []
}
```

## Manual / Guide (`"manual"`)

```json
{
  "scope": "",
  "prerequisites": [],
  "core_workflows": [],
  "pain_points": [],
  "missing_or_unclear": []
}
```

## Book Chapter (`"chapter"`)

```json
{
  "chapter_role": "",
  "central_argument": "",
  "evidence": [],
  "connection_to_book": "",
  "standalone_value": ""
}
```

## General (`"general"`)

```json
{
  "purpose": "",
  "structure": [],
  "key_points": [],
  "notable_quotes_or_data": [],
  "open_questions": []
}
```

## Comparison JSON (`analysis/comparison.json`)

For multi-document reports:

```json
{
  "documents": ["Short label A", "Short label B"],
  "shared_theme": "",
  "shared_backbone": "",
  "key_differences": [
    {
      "dimension": "",
      "a": "",
      "b": ""
    }
  ],
  "thesis": "",
  "writing_strategy": "",
  "caution_points": []
}
```

`thesis` = one sentence the final report should argue.
`writing_strategy` = section ordering, what to compress, what visuals to use.
