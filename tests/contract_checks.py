"""Exercise the source inventory without Bazel, Git history or external packages."""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import contract_coverage as contracts


class Inventory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, name, text):
        path = self.root / "src" / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text, encoding="utf-8")

    def scan(self, code):
        self.write("main.rt", code)
        return contracts.inventory(self.root)

    def test_production_scope(self):
        self.write("laws.rt", "mod helpers; fn only_in_tests() {}")
        self.write("laws/helpers.rt", "#[total] fn check() ensures { true } {}")
        self.write("cli_tests.rt", "pub fn run() {}")
        report = self.scan("""
            #![dialect(Rattle)]
            #[cfg(test)] mod laws;
            mod cli_tests;
            #[test] #[total] fn marked() ensures { true } {}
            #[cfg(test)] impl Helper { fn hidden() {} }
            #[cfg(test)] mod inline { fn hidden() {} }
            #[cfg(test)] pub(crate) fn helper() {}
            #[cfg(not(test))] fn production() { fn nested() {} }
            mod inner { pub fn read() {} }
            trait Reader { fn signature(); fn default() {} }
        """)
        self.assertEqual(report["modules"]["src/laws/helpers.rt"]["functions"], 0)
        self.assertEqual([r["function"] for r in report["functions"]],
                         ["run", "inner::read", "production", "production::nested", "trait Reader::default"])
        self.assertEqual(report["production"]["total"], 0)
        self.assertEqual(report["production"]["ensures"], 0)

    def test_nested_blocks(self):
        report = self.scan("""
            #[cfg(test)] const _: () = { fn test_helper() {} };
            fn outer() {
                #[cfg(test)] { fn excluded() {} }
                let _ = Some({ fn nested() {} 1 });
                let _ = [{ fn other() {} 1 }];
                if !{ fn negated() {} true } {}
            }
        """)
        self.assertEqual([r["function"] for r in report["functions"]],
                         ["outer", "outer::negated", "outer::nested", "outer::other"])

    def test_methods_and_clauses(self):
        report = self.scan("""
            #[total] pub(super) fn value() ensures bound { result <= 1 } {}
            impl<'a> First<'a> {
                fn value(&self)
                    requires { true }
                    ensures sum_requires {
                        (x : ℕ) → result ≡ x
                    }
                    ensures { true }
                { 1 }
            }
            impl Second { fn value(&self) {} }
            fn just_pre() requires { true } {}
            #[total] fn just_total() {}
        """)
        self.assertEqual(report["production"], dict(functions=5, total=2, ensures=3,
                                                    requires=2, with_ensures=2, with_requires=2))
        self.assertEqual(len({r["function"] for r in report["functions"]}), 5)
        self.assertEqual(sum("sha256" in r for r in report["functions"]), 4)

    def test_non_code(self):
        report = self.scan(r'''
            /* fn fake() {} /* nested */ #[total] fn fake() {} */
            macro_rules! wrap { () => { #[total] fn a() ensures { true } {} }; }
            make! { fn b() {} }
            // fn line() ensures { true } {}
            fn real() {
                let a = "escaped \" fn hidden() {";
                let b = br##"fn hidden() {} "# ensures { false }"##;
                let chars = [b'{', b'}', b'\''];
            }
        ''')
        self.assertEqual(report["production"]["functions"], 1)
        self.assertEqual(report["production"]["ensures"], 0)

    def test_unclassified_or_ambiguous_code_fails(self):
        for code in ["fn f() {} fn f() {}", "fn f() {", "/* unfinished",
                     "fn f() ensures bad;", "#[cfg(feature)] mod optional;",
                     "fn f() -> V<{1+1}> ensures { true } {}", "fn f() { #![cfg(test)] }",
                     "fn f() { #[cfg(test)] let a = { fn g() {} }; }"]:
            with self.subTest(code=code), self.assertRaises(ValueError):
                self.scan(code)
        self.write("forgotten.rt", "fn lost() {}")
        with self.assertRaisesRegex(ValueError, "forgotten.rt"):
            self.scan("fn main() {}")

    def test_baseline_follows_declarations(self):
        original = """
            impl First {
                #[total]
                fn read(n: u8) -> u8
                    requires { n < 10 }
                    ensures bound { result ≤ n }
                { n }
            }
            impl Second { fn read(n: u8) -> u8 { n } }
        """
        path = self.root / "review.tsv"
        before = contracts.baseline(self.scan(original))
        path.write_text(before, encoding="utf-8")
        for changed in [
            original.replace("result ≤ n", "result ≤ result"),
            original.replace("bound", "weaker"),
            original.replace("requires { n < 10 }", ""),
            original.replace("n < 10", "n < 5"),
            original.replace("#[total]", ""),
            original.replace("#[total]", "#[cfg(test)] #[total]"),
            original.replace("First", "Tmp").replace("Second", "First").replace("Tmp", "Second"),
            original.replace("u8", "u16"),
            original + "\n#[total] fn new() {}",
            "",
        ]:
            with self.subTest(changed=changed), contextlib.redirect_stderr(io.StringIO()) as error:
                with self.assertRaisesRegex(ValueError, "contract mismatch"):
                    contracts.check(self.scan(changed), path)
                self.assertIn("src/main.rt", error.getvalue())
                self.assertEqual(path.read_text(encoding="utf-8"), before)

        # Bodies go through Rattle, not the baseline. Formatting has no effect.
        harmless = original.replace("result ≤ n", "result\n/* comment */ ≤    n").replace("{ n }", "{ 0 }")
        contracts.check(self.scan(harmless + "\nfn helper() {}"), path)

    def test_ghost_fields_and_models(self):
        original = """
            ghost { from RattleIntegers.Integer use ◌%ℤ◌ };
            #[cfg(test)] struct Test { ghost hidden: { true }, }
            struct Digit { value: u64, ghost bound: { value < 10 }, }
            impl Model for Digit {
                ghost Value = { ℕ };
                ghost Digit = { λ value. value };
            }
        """
        report = self.scan(original)
        self.assertEqual(report["production"]["functions"], 0)
        self.assertEqual(len(report["ghosts"]), 3)
        before = contracts.baseline(report)
        self.assertIn("struct Digit::ghost bound", before)
        self.assertIn("impl Model for Digit::ghost Digit", before)
        for changed in [original.replace("< 10", "< 11"), original.replace(". value", ". 0"),
                        original.replace("Digit", "Other"), original.replace("ℕ", "ℤ")]:
            self.assertNotEqual(contracts.baseline(self.scan(changed)), before)

    def test_register_is_exact_and_read_only(self):
        self.scan("#[total] fn value() ensures { true } {}")
        script = self.root / "scripts/contract_coverage.py"
        script.parent.mkdir()
        script.write_bytes((ROOT / "scripts/contract_coverage.py").read_bytes())
        path = script.parent / contracts.BASELINE.name

        def run(option, expected=0):
            p = subprocess.run([sys.executable, "-I", str(script), option],
                               text=True, capture_output=True, cwd=self.root)
            self.assertEqual(p.returncode, expected, p.stderr)
            return p

        self.assertIn(path.name, run("--check", 1).stderr)
        self.assertFalse(path.exists())
        proposed = run("--baseline").stdout
        self.assertEqual(proposed, run("--baseline").stdout)
        self.assertFalse(path.exists())
        for text in ("", "malformed\n", proposed + proposed.splitlines(keepends=True)[1]):
            path.write_text(text, encoding="utf-8")
            self.assertIn("mismatch", run("--check", 1).stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), text)
        path.write_text(proposed, encoding="utf-8")
        self.assertIn("1/1 functions", run("--check").stdout)
        data = json.loads(run("--json").stdout)
        self.assertEqual(data["production"]["with_ensures"], 1)
        self.assertEqual(data["functions"][0]["function"], "value")

    def test_initial_guarantees(self):
        # Even a regenerated file cannot silently lower the initial counts.
        # Review actual formula changes in the baseline diff, separately.
        report = contracts.inventory(ROOT)
        contracts.check(report, contracts.BASELINE)
        self.assertGreaterEqual(len(report["ghosts"]), 6)
        for metric, floor in dict(with_ensures=58, ensures=249, with_requires=6,
                                  requires=6, total=55).items():
            self.assertGreaterEqual(report["production"][metric], floor, metric)


if __name__ == "__main__":
    unittest.main()
