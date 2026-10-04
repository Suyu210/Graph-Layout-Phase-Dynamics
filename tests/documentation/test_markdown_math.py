import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.check_markdown_math import (
    FORBIDDEN_MACROS, main, scan_markdown, tracked_markdown,
)

ROOT = Path(__file__).resolve().parents[2]


def codes(text):
    return {issue.code for issue in scan_markdown(text).issues}


def block(formula, fence="```"):
    return f"{fence}math\n{formula}\n{fence}\n"


class MarkdownMathTests(unittest.TestCase):
    def test_original_stress_failure_and_repaired_equation(self):
        original = r"\sigma(X)=\sum_{i<j}w_{ij}\bigl(\|x_i-x_j\|-\delta_{ij}\bigr)^2."
        self.assertEqual(codes("$$\n" + original + "\n$$"), {"bare-display", "raw-angle"})
        self.assertEqual(codes(block(original.replace("<", r"\lt "))), set())

    def test_original_laplacian_failure_and_repaired_equation(self):
        original = r"\operatorname{tr}(X^\top LX)=\sum_{(i,j)\in E}A_{ij}\|x_i-x_j\|^2"
        self.assertEqual(codes(block(original)), {"forbidden-macro"})
        self.assertEqual(codes(block(original.replace(r"\operatorname", r"\mathrm"))), set())

    def test_each_blocked_macro_and_frontend_substring_semantics(self):
        for macro in FORBIDDEN_MACROS:
            for prefix in ("\\", "\\$", "\\${"):
                with self.subTest(macro=macro, prefix=prefix):
                    self.assertIn("forbidden-macro", codes(block(prefix + macro + "Suffix{x}")))

    def test_norms_and_angles_only_inside_math(self):
        self.assertEqual(codes(r"$\|x\|$"), {"inline-norm"})
        self.assertEqual(codes(r"$\lVert x\rVert$"), set())
        self.assertEqual(codes(r"$x>0$ and $x<1$"), {"raw-angle"})
        self.assertEqual(codes(r"$x\gt 0$ and $x\lt 1$"), set())
        self.assertEqual(codes(r"Plain x < y > z and \| are not math."), set())
        self.assertEqual(codes(r"$\<x\>$"), {"raw-angle"})

    def test_examples_in_code_are_ignored(self):
        examples = (
            "```powershell\n$x = '<'; $$; \\operatorname{x}\n```\n",
            "~~~~text\n```math\n$x<0$\n```\n~~~~\n",
            r"Use `$x<0$`, ``$\operatorname{x}$ `example` ``, and `\|`.",
            "A multi-line `code\n$broken\nspan` is also code.",
            r"An escaped \` followed by `code $x<0$`.",
            "```shell\n$x<0\n",  # An unclosed ordinary fence still contains code.
        )
        for text in examples:
            with self.subTest(text=text):
                scan = scan_markdown(text)
                self.assertEqual(scan.issues, [])
                self.assertEqual(scan.formulas, [])

    def test_currency_and_escaped_dollars(self):
        self.assertEqual(codes(r"Costs $5 and $10. Escaped \$x and \$20."), set())
        self.assertEqual(len(scan_markdown("A $5$ coefficient and $x$.").formulas), 2)
        self.assertEqual(len(scan_markdown(r"\\$x$").formulas), 1)
        self.assertEqual(codes("It costs $5; use $x<0$ to test."), {"raw-angle"})
        self.assertEqual(codes("Prices $20 and $30; let $x<0$."), {"raw-angle"})
        self.assertEqual(len(scan_markdown("$5 x$").formulas), 1)

    def test_backtick_math_is_still_checked(self):
        self.assertEqual(codes(r"$`x<0`$"), {"raw-angle"})

    def test_fence_lengths_markers_and_line_numbers(self):
        self.assertEqual(codes("  ~~~~math\nx=1\n  ~~~~~\n"), set())
        self.assertEqual(codes("````math\nx=1\n```\n"), {"unclosed-fence"})
        self.assertEqual(codes("~~~math\nx=1\n```\n"), {"unclosed-fence"})
        self.assertEqual(codes("```math extra-info\nx>0\n```\n"), {"raw-angle"})
        issues = scan_markdown("Title\n\n```math\nx>0\n```\n").issues
        self.assertEqual([(issue.line, issue.code) for issue in issues], [(4, "raw-angle")])

    def test_unclosed_delimiters(self):
        self.assertIn("unclosed-inline", codes("Let $x be a state."))
        self.assertIn("unclosed-inline", codes("Let x$"))
        self.assertIn("unclosed-inline", codes("The value x$ is positive."))
        self.assertIn("unclosed-inline", codes("$x\n+y$"))
        self.assertEqual(codes("$$\nx=1"), {"bare-display", "unclosed-display"})
        self.assertEqual(codes("```math\nx=1"), {"unclosed-fence"})
        self.assertEqual(codes("$$x=1$$"), {"bare-display"})

    def test_nested_dollars_inside_math_fences(self):
        self.assertEqual(codes(block("$x$")), {"nested-delimiter"})
        self.assertEqual(codes(block("$$x$$")), {"nested-delimiter"})
        self.assertEqual(codes(block(r"\text{Price: }\$5")), set())

    def test_formula_and_page_resource_boundaries(self):
        # Scores follow the frontend: every left brace counts, even \\{.
        at_limit = r"\{" * 999
        self.assertEqual(codes(block(at_limit)), set())
        self.assertEqual(codes(block(at_limit + "{")), {"formula-budget"})
        self.assertEqual(codes(block(at_limit) * 2), set())
        self.assertEqual(codes(block(at_limit) * 2 + "$x$"), {"page-budget"})
        self.assertEqual(sum(f.brace_score for f in scan_markdown("$x$ and $y$").formulas), 2)

    def test_git_scope_and_explicit_negative_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            tracked, ignored = root / "with space.md", root / "untracked.md"
            tracked.write_text("$x$", encoding="utf-8")
            ignored.write_text(block(r"\operatorname{x}"), encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "with space.md"], check=True)
            self.assertEqual(tracked_markdown(root), [tracked])
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                self.assertEqual(main([str(ignored)]), 1)
            self.assertIn("forbidden-macro", errors.getvalue())
            self.assertIn("does not guarantee GitHub page rendering", output.getvalue())

    def test_default_uses_working_repository_and_explicit_path_needs_no_git(self):
        script = ROOT / "scripts" / "check_markdown_math.py"
        with tempfile.TemporaryDirectory() as directory:
            outside = Path(directory)
            repository = outside / "repository"
            subprocess.run(["git", "init", "-q", str(repository)], check=True)
            (repository / "README.md").write_text("$x$", encoding="utf-8")
            subprocess.run(["git", "-C", str(repository), "add", "README.md"], check=True)
            subdirectory = repository / "nested"
            subdirectory.mkdir()
            result = subprocess.run([sys.executable, str(script)], cwd=subdirectory,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("1 Markdown files and 1 formulas", result.stdout)
            sample = outside / "sample.md"
            sample.write_text("$x>0$", encoding="utf-8")
            result = subprocess.run([sys.executable, str(script), str(sample)], cwd=outside,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("raw-angle", result.stderr)

    def test_current_project_formulas(self):
        paths = tracked_markdown(ROOT)
        scans = [(path, scan_markdown(path.read_text(encoding="utf-8-sig"))) for path in paths]
        failures = [(str(path.relative_to(ROOT)), issue) for path, scan in scans for issue in scan.issues]
        self.assertEqual(failures, [])
        self.assertGreater(sum(len(scan.formulas) for _, scan in scans), 0)

    def test_formula_counts_from_a_fixed_example(self):
        scan = scan_markdown("$x$ and $y$.\n" + block("z=1") + "Use `$ignored$`.")
        self.assertEqual(len(scan.formulas), 3)
        self.assertEqual(sum(formula.display for formula in scan.formulas), 1)


if __name__ == "__main__":
    unittest.main()
