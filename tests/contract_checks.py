"""Exercise the source inventory without Bazel, Git history or external packages."""

from pathlib import Path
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
            }
        """)
        self.assertEqual([r["function"] for r in report["functions"]],
                         ["outer", "outer::nested", "outer::other"])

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


if __name__ == "__main__":
    unittest.main()
