# Project Prompt: Advanced AI Excel Expert Assistant

Build an advanced AI assistant dedicated exclusively to Microsoft Excel.

The assistant should work like ChatGPT or Claude, but it must specialize in Excel formulas, workbook analysis, debugging, automation, data transformation, reporting, dashboards, Power Query, Power Pivot, and advanced spreadsheet engineering.

This project is not intended to be a basic Excel tutorial application. It should be designed as a professional, advanced Excel copilot for analysts, developers, finance professionals, operations teams, data specialists, and experienced Excel users.

## Project Objective

Create an intelligent conversational Excel assistant that can understand natural-language questions and provide accurate, detailed, context-aware answers.

A user should be able to ask questions such as:

* What does `VLOOKUP` mean?
* How does `VLOOKUP` work?
* Why is my `VLOOKUP` returning `#N/A`?
* Should I use `VLOOKUP`, `XLOOKUP`, or `INDEX` and `MATCH`?
* How can I convert this formula into a dynamic-array formula?
* Why is my workbook slow?
* How can I optimize this nested formula?
* How can I build this dashboard?
* How can I automate this workbook?
* Can you analyze my uploaded Excel file?
* Can you identify incorrect formulas in my workbook?
* Can you explain this formula step by step?
* Can you create a better formula for my requirement?

The assistant must respond conversationally, like a general-purpose AI chatbot, while providing expert-level Excel knowledge.

## Example Assistant Behaviour

When the user asks:

“What does VLOOKUP mean?”

The assistant should not provide only a dictionary definition.

It should explain:

### Meaning

`VLOOKUP` means Vertical Lookup.

It searches for a value in the first column of a table and returns a related value from another column in the same row.

### Syntax

```excel
=VLOOKUP(lookup_value, table_array, col_index_num, [range_lookup])
```

### Argument Explanation

* `lookup_value`: The value to search for.
* `table_array`: The range containing the lookup table.
* `col_index_num`: The number of the column from which the result should be returned.
* `range_lookup`: Use `FALSE` for an exact match or `TRUE` for an approximate match.

### Example

```excel
=VLOOKUP(E2,A2:C100,3,FALSE)
```

This formula searches for the value in `E2` inside the first column of `A2:C100` and returns the corresponding value from the third column.

### Important Limitation

`VLOOKUP` can only search from left to right. The lookup column must be the first column of the selected range.

### Modern Alternative

```excel
=XLOOKUP(E2,A2:A100,C2:C100,"Not Found")
```

`XLOOKUP` is usually more flexible because it can search in either direction, supports a custom not-found result, and does not require a column number.

### Common Errors

* The lookup value does not exist.
* One value is stored as text and the other as a number.
* The table range moves when the formula is copied.
* `TRUE` is used instead of `FALSE`.
* Extra spaces exist in the lookup value.
* The wrong column number is used.

This is the expected level of depth for all Excel questions.

## Core Assistant Capabilities

### 1. Advanced Conversational Excel Assistant

Create a chat interface similar to ChatGPT.

The user should be able to:

* Ask follow-up questions.
* Refer to previous messages.
* Paste formulas.
* Paste error messages.
* Upload Excel files.
* Upload CSV files.
* Describe workbook requirements.
* Ask for formula comparisons.
* Request performance improvements.
* Ask for alternative solutions.
* Request explanations at different technical depths.

The assistant must preserve conversation context.

For example:

User:

“Explain this formula.”

```excel
=LET(x,FILTER(A2:D100,D2:D100>5000),SORT(x,4,-1))
```

Follow-up question:

“Can I also return only the top 10 rows?”

The assistant should understand that the second question refers to the previous formula.

## 2. Advanced Formula Explanation Engine

The assistant should explain advanced Excel formulas, including:

* Nested formulas
* Dynamic-array formulas
* Structured references
* Named ranges
* Array calculations
* Lookup combinations
* Recursive `LAMBDA` functions
* Financial formulas
* Statistical formulas
* Conditional aggregation
* Text-parsing formulas
* Date calculations
* Multi-criteria formulas
* Spill behaviour
* Implicit intersection
* Volatile functions

For every formula, explain:

* The overall purpose
* Each function
* Each argument
* Calculation order
* Intermediate results
* Expected output
* Possible errors
* Performance concerns
* Excel-version compatibility
* Improved alternatives

The assistant should be able to break down formulas such as:

```excel
=LET(
    filtered,FILTER(Sales,(Region=H2)*(Date>=H3)*(Date<=H4)),
    sorted,SORTBY(filtered,INDEX(filtered,,5),-1),
    TAKE(sorted,10)
)
```

## 3. Advanced Formula Generator

Allow users to describe complex requirements in natural language.

Example:

“Return the top five products by total revenue for the selected region and date range, ignoring blank products.”

The assistant should:

* Identify assumptions.
* Determine the required columns.
* Generate the formula.
* Explain every component.
* Provide a dynamic-array solution.
* Provide a backward-compatible solution where possible.
* Mention performance considerations.
* Provide a reusable version using `LET` or `LAMBDA`.
* Warn about unsupported Excel versions.

Supported advanced functions should include:

* `XLOOKUP`
* `XMATCH`
* `INDEX`
* `MATCH`
* `FILTER`
* `SORT`
* `SORTBY`
* `UNIQUE`
* `SEQUENCE`
* `TAKE`
* `DROP`
* `CHOOSECOLS`
* `CHOOSEROWS`
* `HSTACK`
* `VSTACK`
* `TOCOL`
* `TOROW`
* `WRAPROWS`
* `WRAPCOLS`
* `TEXTSPLIT`
* `TEXTBEFORE`
* `TEXTAFTER`
* `LET`
* `LAMBDA`
* `MAP`
* `REDUCE`
* `SCAN`
* `BYROW`
* `BYCOL`
* `MAKEARRAY`
* `SUMIFS`
* `COUNTIFS`
* `SUMPRODUCT`
* `AGGREGATE`
* `SUBTOTAL`
* `OFFSET`
* `INDIRECT`

The assistant should recommend non-volatile alternatives when possible.

## 4. Formula Debugging and Root-Cause Analysis

The assistant must diagnose:

* `#N/A`
* `#VALUE!`
* `#REF!`
* `#DIV/0!`
* `#NAME?`
* `#NUM!`
* `#NULL!`
* `#SPILL!`
* `#CALC!`
* Circular references
* Broken external links
* Incorrect structured references
* Mismatched arrays
* Data-type mismatches
* Locale-related formula issues
* Incorrect date serial values
* Floating-point precision problems
* Hidden characters
* Non-breaking spaces
* Text-formatted numbers
* Inconsistent range sizes

For each issue, return:

* Root cause
* Diagnostic steps
* Corrected formula
* Alternative formula
* Prevention method
* Performance impact
* Relevant workbook assumptions

The assistant should distinguish between syntax errors, data-quality errors, logic errors, and workbook-structure errors.

## 5. Formula Optimization

The assistant should analyze formulas for performance and maintainability.

It should detect:

* Full-column references used unnecessarily
* Excessive volatile functions
* Repeated calculations
* Deeply nested `IF` statements
* Repeated lookup operations
* Large array calculations
* Excessive conditional formatting
* Unnecessary external links
* Repeated `INDIRECT` or `OFFSET`
* Inefficient `SUMPRODUCT` formulas
* Formulas that should use helper columns
* Formulas that should use `LET`
* Formulas that should be moved to Power Query

The assistant should provide:

* The original formula
* Identified problems
* Optimized formula
* Explanation of the improvement
* Expected performance benefit
* Trade-offs

## 6. Workbook Analysis

Allow users to upload `.xlsx`, `.xlsm`, and `.csv` files.

The assistant should inspect the workbook and produce an advanced technical report.

The analysis should include:

* Workbook metadata
* Worksheet inventory
* Used ranges
* Named ranges
* Excel tables
* Formulas
* Formula dependencies
* Cross-sheet references
* External links
* Hidden and very hidden sheets
* Merged cells
* Data validation
* Conditional formatting
* Charts
* PivotTables
* Pivot caches
* Defined names
* Protected worksheets
* Duplicate data
* Missing values
* Inconsistent data types
* Suspicious formulas
* Volatile functions
* Broken references
* Large formulas
* Workbook complexity
* Potential performance bottlenecks

The report should identify the sheet, cell, formula, issue, severity, and recommended fix.

## 7. Workbook Formula Audit

Create an audit engine that can:

* Detect inconsistent formulas across a range.
* Identify hard-coded values inside formula regions.
* Find formulas that differ from neighbouring formulas.
* Detect overwritten formulas.
* Detect broken references.
* Find circular references where possible.
* Detect repeated logic.
* Identify formulas with unusual dependencies.
* Compare similar worksheets.
* Find hidden constants.
* Identify cells using volatile functions.
* Detect formulas referencing empty cells.
* Produce a formula lineage report.

Example output:

| Sheet     | Cell | Severity | Issue                                 | Recommendation               |
| --------- | ---- | -------: | ------------------------------------- | ---------------------------- |
| Sales     | G47  |     High | Formula differs from surrounding rows | Compare with G46 and G48     |
| Summary   | C12  |     High | Broken reference                      | Replace deleted source range |
| Forecast  | F21  |   Medium | Uses volatile `OFFSET`                | Replace with `INDEX`         |
| Dashboard | B8   |      Low | Full-column reference                 | Restrict range               |

## 8. Advanced Data-Cleaning Assistant

The assistant should identify and correct:

* Duplicate records
* Blank values
* Mixed date formats
* Text-formatted numbers
* Inconsistent categories
* Extra spaces
* Non-printable characters
* Non-breaking spaces
* Incorrect decimal separators
* Mixed currencies
* Invalid emails
* Invalid phone numbers
* Outliers
* Inconsistent capitalization
* Partial matches
* Incorrect delimiters
* Combined fields
* Split fields

Provide solutions using:

* Excel formulas
* Dynamic arrays
* Power Query
* Python with Pandas
* OpenPyXL when workbook-level editing is needed

The assistant should explain which method is most suitable and why.

## 9. Power Query Assistant

The project should include advanced Power Query support.

The assistant should:

* Explain M code.
* Generate M code.
* Debug Power Query errors.
* Optimize query steps.
* Suggest query folding improvements.
* Combine multiple files.
* Merge and append tables.
* Unpivot data.
* Pivot data.
* Group records.
* Create custom columns.
* Handle null values.
* Transform dates and text.
* Build reusable functions.
* Explain refresh failures.
* Identify privacy-level issues.
* Recommend staging queries.

Example request:

“Combine all Excel files from a folder, promote the first row as headers, remove blank rows, and add the source filename.”

The assistant should provide the Power Query steps and M code.

## 10. Power Pivot and DAX Assistant

Add support for:

* Data models
* Table relationships
* Star schemas
* Measures
* Calculated columns
* Filter context
* Row context
* Context transition
* Time intelligence
* `CALCULATE`
* `FILTER`
* `SUMX`
* `RELATED`
* `ALL`
* `ALLSELECTED`
* `VALUES`
* `DISTINCTCOUNT`
* `DATEADD`
* `SAMEPERIODLASTYEAR`
* `TOTALYTD`

The assistant should explain whether logic belongs in:

* An Excel formula
* Power Query
* A calculated column
* A DAX measure
* A PivotTable

## 11. PivotTable Assistant

The assistant should:

* Recommend PivotTable layouts.
* Diagnose incorrect totals.
* Explain grouping problems.
* Suggest calculated fields.
* Recommend slicers.
* Explain distinct counts.
* Fix refresh issues.
* Identify incorrect source ranges.
* Explain PivotTable cache behaviour.
* Suggest data-model usage.
* Recommend measures instead of calculated fields where appropriate.

## 12. Dashboard Engineering Assistant

The assistant should help design professional dashboards.

It should support:

* KPI selection
* Dashboard layout
* Dynamic titles
* Slicers
* Timelines
* Interactive charts
* Variance analysis
* Actual versus budget reporting
* Trend analysis
* Conditional formatting
* Traffic-light indicators
* Dynamic ranges
* Executive summaries
* Scenario analysis
* Forecast displays

The assistant should provide recommendations based on:

* Business objective
* Audience
* Update frequency
* Data volume
* Interactivity requirements
* Excel version
* Workbook performance

## 13. Excel Automation

Support automation using:

* Office Scripts
* VBA
* Python
* OpenPyXL
* Pandas
* Power Automate

The assistant should help users:

* Generate VBA macros.
* Explain existing VBA code.
* Debug VBA errors.
* Write Office Scripts.
* Automate workbook formatting.
* Import data.
* Export reports.
* Create worksheets.
* Apply formulas.
* Generate charts.
* Refresh queries.
* Create recurring reporting workflows.

The assistant must explain security risks before handling macro-enabled files.

## 14. Advanced RAG Knowledge System

Build a Retrieval-Augmented Generation system using trusted Excel documentation.

The knowledge base should include:

* Official Microsoft Excel documentation
* Function reference documentation
* Power Query documentation
* DAX documentation
* Office Scripts documentation
* OpenPyXL documentation
* Internal formula examples
* Error-resolution guides
* Performance best practices
* Workbook auditing rules

The RAG pipeline should include:

* Document ingestion
* Metadata extraction
* Semantic chunking
* Embedding generation
* Vector storage
* Hybrid search
* Reranking
* Source citation
* Version-aware retrieval
* Duplicate detection
* Query expansion
* Retrieval evaluation

The assistant must cite sources when an answer depends on retrieved documentation.

## 15. AI Reasoning Workflow

For every Excel request, the assistant should internally follow this process:

1. Identify the user’s objective.
2. Determine the relevant Excel feature.
3. Identify missing workbook assumptions.
4. Examine formulas, ranges, and data types.
5. Generate one or more possible solutions.
6. Validate syntax.
7. Check Excel-version compatibility.
8. Consider performance.
9. Compare alternatives.
10. Produce a structured answer.

Do not expose private chain-of-thought reasoning. Provide a concise explanation of the solution and validation steps.

## 16. Response Modes

Support the following answer modes:

### Concise Mode

Return the solution with a short explanation.

### Expert Mode

Return technical details, edge cases, alternatives, and performance notes.

### Debug Mode

Focus on root-cause analysis and validation steps.

### Audit Mode

Return workbook risks, severity levels, affected cells, and recommendations.

### Formula Engineering Mode

Return optimized, reusable, and maintainable formulas.

### Automation Mode

Return VBA, Office Scripts, Python, or Power Query solutions.

Expert Mode should be the default.

## 17. Response Structure

For formula questions, return:

* Recommended formula
* Formula purpose
* Argument breakdown
* Calculation flow
* Assumptions
* Compatibility
* Common failure points
* Optimized alternative
* Validation example

For debugging questions, return:

* Root cause
* Evidence
* Diagnostic steps
* Corrected formula
* Alternative solution
* Prevention
* Performance notes

For workbook analysis, return:

* Executive summary
* Workbook structure
* Critical issues
* Formula audit
* Data-quality issues
* Performance risks
* Security concerns
* Recommended changes
* Affected cells and ranges

## 18. Recommended Technology Stack

Use:

* Python 3.12 or later
* FastAPI
* Pydantic
* PostgreSQL
* SQLAlchemy
* React or Next.js
* TypeScript
* OpenAI API or a configurable LLM provider
* OpenPyXL
* Pandas
* LibreOffice headless only when necessary for workbook recalculation
* Chroma, Qdrant, Weaviate, or PostgreSQL with pgvector
* Redis for caching
* Celery or a similar job queue for large workbook analysis
* Docker
* Pytest
* Playwright
* GitHub Actions

Keep the LLM provider, embedding provider, and vector store replaceable through interfaces.

## 19. Suggested Architecture

Create the following components:

* Chat frontend
* Backend API
* Authentication service
* Conversation service
* LLM orchestration service
* Excel formula service
* Formula parsing service
* Workbook-analysis engine
* Workbook-audit engine
* Workbook-editing engine
* RAG retrieval service
* Power Query service
* DAX service
* Automation service
* File-security service
* Evaluation service
* Database
* Vector database
* Background-task worker

## 20. Suggested Repository Structure

```text
advanced-ai-excel-assistant/
├── frontend/
│   ├── app/
│   ├── components/
│   ├── services/
│   └── tests/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── prompts/
│   │   ├── security/
│   │   └── services/
│   │       ├── chat/
│   │       ├── llm/
│   │       ├── rag/
│   │       ├── formula_parser/
│   │       ├── formula_generator/
│   │       ├── formula_debugger/
│   │       ├── formula_optimizer/
│   │       ├── workbook_analyzer/
│   │       ├── workbook_auditor/
│   │       ├── workbook_editor/
│   │       ├── power_query/
│   │       ├── dax/
│   │       └── automation/
│   └── tests/
├── workers/
├── knowledge_base/
├── evaluation/
├── sample_workbooks/
├── scripts/
├── docs/
├── docker/
├── .github/
│   ├── workflows/
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
└── pyproject.toml
```

## 21. Advanced MVP

The first release should still be manageable, but it must demonstrate advanced functionality.

Include:

* ChatGPT-style conversational interface
* Conversation memory
* Advanced formula explanation
* Formula generation
* Formula debugging
* Formula optimization
* Excel-version compatibility checks
* Excel and CSV uploads
* Workbook structure analysis
* Formula auditing
* Data-quality detection
* RAG with citations
* Downloadable workbook-analysis report
* Secure authentication
* Docker setup
* Automated testing
* GitHub Actions

Power Query, DAX, VBA, Office Scripts, and full workbook editing can be added after the first release.

## 22. Security Requirements

Implement:

* File-extension validation
* MIME-type validation
* File-size limits
* Malware scanning where available
* Filename sanitization
* Path-traversal protection
* Temporary isolated storage
* Automatic file deletion
* Macro detection
* No macro execution
* No external-link execution
* No unrestricted formula evaluation
* API-key protection
* Authentication
* Authorization
* Rate limiting
* Audit logging without workbook data
* Prompt-injection protection
* Restricted tool permissions

Never modify the original uploaded workbook.

## 23. Testing Requirements

Add tests for:

* Formula parsing
* Formula generation
* Formula explanation
* Formula debugging
* Formula optimization
* Excel-version compatibility
* Workbook parsing
* Workbook auditing
* Corrupted files
* Password-protected files
* Macro-enabled files
* Hidden worksheets
* External links
* Formula inconsistencies
* Data-type mismatches
* RAG retrieval
* Citation quality
* Prompt injection
* File-security controls
* API endpoints
* Authentication
* Conversation context

## 24. Evaluation Dataset

Create an expert-level evaluation dataset containing:

* Complex lookup formulas
* Dynamic-array formulas
* Nested `LET` formulas
* `LAMBDA` formulas
* Financial models
* Date calculations
* Multi-criteria formulas
* Formula-performance problems
* Workbook-audit examples
* Power Query errors
* DAX questions
* Dashboard-design scenarios
* Broken external references
* Circular references
* Inconsistent formula ranges
* Large-workbook performance cases

Evaluate:

* Formula correctness
* Explanation accuracy
* Root-cause accuracy
* Optimization quality
* Workbook-audit precision
* Retrieval relevance
* Citation correctness
* Context retention
* Security compliance
* Response latency

## 25. GitHub Requirements

Prepare the project as a professional portfolio and open-source repository.

Include:

* Detailed README
* Architecture diagram
* Screenshots
* Demo GIF or video instructions
* API documentation
* Local installation guide
* Docker instructions
* Environment-variable guide
* Example prompts
* Sample workbooks
* Evaluation results
* Security documentation
* Contribution guidelines
* Issue templates
* Pull-request template
* Automated tests
* GitHub Actions
* Development roadmap
* License

Never commit secrets, uploaded workbooks, personal datasets, generated temporary files, or model credentials.

## 26. Instructions for Codex

Act as:

* A senior AI engineer
* A senior Python developer
* An Excel formula expert
* A spreadsheet-audit specialist
* A full-stack architect
* A RAG engineer
* A security engineer
* A test engineer

First produce:

1. Refined project scope
2. Advanced MVP definition
3. System architecture
4. Architecture diagram
5. Technology decisions
6. Database design
7. API contract
8. RAG design
9. Workbook-analysis design
10. Formula-audit design
11. Security threat model
12. Evaluation strategy
13. Repository structure
14. Phased implementation plan

Then implement the project incrementally.

For every implementation step:

1. State the objective.
2. List the files being created or changed.
3. Explain important design decisions.
4. Write complete production-quality code.
5. Use type hints.
6. Add validation.
7. Add structured error handling.
8. Add tests.
9. Provide commands to run the tests.
10. Update documentation.
11. Suggest a Git commit message.

Do not generate the entire project in one uncontrolled response.

Divide the implementation into small, reviewable phases and commits.

Do not claim that code works unless it has been tested.

Do not use placeholder implementations for core functionality.

Do not expose secrets or private reasoning.

At the end of every phase, provide:

* Completed functionality
* Files changed
* Test results
* Commands used
* Known limitations
* Security considerations
* Next implementation step
* Suggested Git commit message
