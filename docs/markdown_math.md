# Writing mathematics for GitHub

This is a maintenance guide for editing the README and research notes. For the mathematics of the project, start with the [formulation](02_formulation.md) or the [project walkthrough](../reports/project_walkthrough.md).

Each example below shows the rendered notation first. Expand **Show Markdown source** only when you want to copy or compare the markup; text inside those source blocks is deliberately displayed as code.

GitHub documents inline expressions and display blocks in [Writing mathematical expressions](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/writing-mathematical-expressions). The conventions here address the parsing and command restrictions encountered in this repository. A formula working in a local editor or ordinary MathJax still needs to be checked on GitHub.

## Source conventions

### Display equations

The weighted Laplacian is

```math
L=\mathrm{diag}(s_0,\ldots,s_{n-1})-A.
```

Its quadratic form measures disagreement along weighted edges. Put each display equation in its own `math` fence, with blank lines around the block. Keep the opening and closing fences on separate lines, without dollar delimiters inside.

<details>
<summary>Show Markdown source — display equation</summary>

~~~text
The weighted Laplacian is

```math
L=\mathrm{diag}(s_0,\ldots,s_{n-1})-A.
```

Its quadratic form measures disagreement along weighted edges.
~~~

</details>

### Inline expressions and inequalities

An undirected edge is counted once by taking $i\lt j$, with positive weight $A_{ij}\gt 0$.

For short expressions in prose, use paired inline dollar delimiters. Keep prose punctuation outside them unless it belongs to the expression. Use TeX commands for strict inequalities: literal angle brackets can interact with HTML parsing after Markdown has already been converted.

<details>
<summary>Show Markdown source — inline expressions and inequalities</summary>

~~~text
An undirected edge is counted once by taking $i\lt j$, with positive weight $A_{ij}\gt 0$.

Avoid:  $i<j$ and $A_{ij}>0$
Use:    $i\lt j$ and $A_{ij}\gt 0$
~~~

</details>

### Norms

The force magnitude is $\lVert F_i\rVert$.

Use named delimiters for inline norms. Escaped or repeated pipe characters are fragile in Markdown, particularly inside tables.

<details>
<summary>Show Markdown source — norms</summary>

~~~text
The force magnitude is $\lVert F_i\rVert$.

Avoid:  $\|F_i\|$ or $||F_i||$
Use:    $\lVert F_i\rVert$
~~~

</details>

### Trace and diagonal notation

The trace expression used for layout variation is

```math
\mathrm{tr}(X^\top LX).
```

Write the simple upright identifiers for trace and diagonal matrices with `mathrm`, as in this expression and the Laplacian above. The `operatorname` command was rejected by the GitHub component checked for this project.

<details>
<summary>Show Markdown source — trace and diagonal notation</summary>

~~~text
Avoid:  \operatorname{tr}(X^\top LX)
Use:    \mathrm{tr}(X^\top LX)

Avoid:  \operatorname{diag}(s)-A
Use:    \mathrm{diag}(s)-A
~~~

</details>

These replacements preserve the intended notation for these two identifiers. They are not a general translation of every custom TeX operator. Check spacing and meaning when introducing other notation. Keep examples of unsupported commands inside ordinary `text` or code fences, not live math blocks.

## Why the same source can behave differently

The rendering path has more than one parser. GitHub first converts Markdown to HTML containing math elements. The frontend component then reads that text, parses it as HTML again, applies restrictions, and invokes its configured MathJax converter. An expression can survive the Markdown API and still be changed or rejected at the next stage.

The [GitHub math-renderer component inspected on 4 October 2026](https://github.githubassets.com/assets/chunk-lazy-element-math-renderer-1c2016bc486d9b6f.js) contains an explicit blocked-command list and expression-size limits, in addition to its MathJax configuration. The [corresponding MathJax bundle](https://github.githubassets.com/assets/chunk-52-e746e55a34dce70d.js) and [safe extension](https://github.githubassets.com/assets/safe-49ee9c24bbfa9b5b.js) formed the tested snapshot. These asset names and restrictions may change; they are evidence for that date, not a stable public API or a permanent compatibility guarantee.

Do not expand support merely because a command exists in TeX or upstream MathJax. If GitHub changes the component, review the static checker and repeat browser validation with the new behavior.

## Check each layer separately

Run the repository's offline check before reviewing a math edit:

~~~sh
python scripts/check_markdown_math.py
~~~

This is static linting. It detects the source patterns and blocked commands encoded in the checker; it neither converts TeX nor opens a browser. A clean result is a useful first check, not a rendering certificate. By default it reads Git-tracked Markdown in the current repository; pass a new file explicitly or stage it before checking. The [Markdown math workflow](../.github/workflows/markdown-math.yml) runs the checker and its regression tests on relevant pushes and pull requests.

| Check | What it establishes | What it does not establish |
| --- | --- | --- |
| Offline source lint | The checked files avoid the known source hazards | MathJax conversion, readable layout, or current GitHub compatibility |
| GitHub Markdown API | GitHub can convert the submitted Markdown to HTML; math elements can be counted and their text inspected | Execution of the frontend math restrictions or successful visual rendering |
| GitHub page in a browser | The tested page and formulas display under the observed browser and frontend version | Future behavior, every browser, or uninspected formulas |
| Current official component in a browser fixture | The component's actual restriction and conversion paths run against the supplied formulas | A complete GitHub page test when surrounding services or DOM helpers are adapted |
| Remote file identity | The published file matches the source that was checked | Any rendering behavior by itself |

Use the [Markdown REST API](https://docs.github.com/en/rest/markdown/markdown) as an intermediate check. Inspect returned formula text as well as the HTTP status: a successful response alone does not show whether characters survived correctly. Count inline and display expressions so a missing formula cannot be mistaken for a passing one.

For browser validation, inspect the rendered output and any error panels. A current-component fixture should include a known failing expression to show that the restriction path is active. Keep each document's rendering context separate, as on GitHub, rather than combining an entire repository into one artificially large document. Record the browser, component version or asset hashes, formula counts, failures, and any adapted dependencies. A plain MathJax preview is useful for typography but cannot substitute for this check.

After publication, verify the remote branch or commit and compare the changed file's Git blob identifier with the tested source. For example, `git rev-parse HEAD:README.md` gives the committed README's blob identifier; compare it with the remote file at the intended revision. A working-tree edit is not evidence that the same edit has reached GitHub.

## Recorded regression check

On 4 October 2026, the unmodified GitHub component and its bundled MathJax 3.2.0 converted all **109 expressions across five documents**, with zero reported errors: README 43, formulation 9, methods 1, visual expression 21, and walkthrough 35. The old operatorname expression was retained as a negative control and produced the expected message:

<details>
<summary>Show the historical error message from the negative control</summary>

~~~text
The following macros are not allowed: operatorname
~~~

</details>

The browser fixture adapted element registration, error templates, telemetry, and the final DOM sanitizer/Trusted Types helpers. The component's restriction checks, TeX conversion, MathJax configuration, and safe extension ran unchanged. This supports the formula regression result; it is not a complete test of an authenticated GitHub repository page or its DOM security integration. The three changed remote file blobs were also confirmed to match the corrected sources at commit `319a5b0`.

The count describes that revision, not a required formula total for future edits. Report documentation checks separately from numerical reproduction results. The [verification record](../reports/verification.md#github-mathematics) states the same validation boundary alongside the other project checks.
