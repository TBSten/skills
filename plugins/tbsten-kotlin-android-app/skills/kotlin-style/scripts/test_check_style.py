"""Tests for check_style.py. Run: python3 -m unittest test_check_style.py"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import check_style  # noqa: E402


def rules(source: str) -> list[tuple[str, int]]:
    with tempfile.NamedTemporaryFile("w", suffix=".kt", delete=False) as f:
        f.write(source)
    try:
        return [(x.rule, x.line) for x in check_style.check_file(f.name, f.name)]
    finally:
        os.unlink(f.name)


class CheckStyleTest(unittest.TestCase):
    def test_comments_and_strings_are_ignored(self):
        src = '// a!! as B\n/* x as Y\n !! */\nval s = "a!! as B \\"q\\""\nval r = """as Foo !!"""\n'
        self.assertEqual(rules(src), [])

    def test_template_expression_is_code(self):
        self.assertEqual(rules('val s = "${x!!}"\n'), [("no-not-null-assertion", 1)])

    def test_safe_cast_and_import_alias_are_allowed(self):
        self.assertEqual(rules("import a.B as C\nval t = x as? String ?: return\n"), [])

    def test_unsafe_cast(self):
        self.assertEqual(self.only("val t = x as String\nval u = (y as Foo).bar\n", "no-unsafe-cast"), [1, 2])

    def test_std_precondition(self):
        src = "fun f() { check(a)\n require(b) { \"m\" }\n error(\"x\") }\nfun g() = scope.require(a)\nfun require(c: Boolean) {}\n"
        self.assertEqual([r for r, _ in rules(src)], ["no-std-precondition"] * 3)

    def test_else_in_when_with_subject(self):
        src = (
            "fun f(x: S) = when (x) {\n"
            "    is S.A -> 1\n"
            "    else -> when { a -> 2\n else -> 3 }\n"
            "}\n"
            "fun g() = when { a -> 1\n else -> 2 }\n"
            "fun h(x: S) = when (x) { is S.A -> if (b) 1 else 2\n is S.B -> 3 }\n"
        )
        self.assertEqual(rules(src), [("no-else-on-sealed-when", 3)])

    def test_launched_effect_without_suspend(self):
        src = (
            "LaunchedEffect(Unit) {\n    analytics.log(\"x\")\n}\n"
            "LaunchedEffect(key) { flow.collect { onEvent(it) } }\n"
            "LaunchedEffect(key) {\n    delay(100)\n}\n"
        )
        self.assertEqual(self.only(src, "launched-effect-without-suspend"), [1])

    def test_newline_concat(self):
        self.assertEqual(rules('val u = "a\\n" + "b"\n'), [("no-newline-concat", 1)])
        self.assertEqual(rules('val u = s + "\\n"\nval v = "a\\nb"\n'), [])

    def test_const_pascal_case(self):
        src = "const val MAX_RETRY = 3\nprivate const val TIMEOUT: Long = 1\nconst val MaxRetry = 3\nconst val X = 1\nval FOO_BAR = 1\n"
        self.assertEqual(rules(src), [("const-pascal-case", 1), ("const-pascal-case", 2)])

    def test_final_newline(self):
        self.assertEqual(rules("val a = 1\nval b = 2"), [("final-newline", 2)])
        self.assertEqual(rules("val a = 1\n"), [])

    def only(self, src, rule):
        return [line for r, line in rules(src) if r == rule]

    def test_one_argument_per_line(self):
        src = (
            "fun f(a: Int, b: Int): Int = a\n"          # 1: declaration
            "fun g(\n    a: Int,\n    b: Int,\n) = 1\n"   # ok
            "val x = f(1, 2)\n"                         # 6: call
            "val y = listOf(\n    1, 2,\n)\n"           # 7: two on one line inside
            "val z = h(single)\n"                       # ok
            "class C(val a: Int, val b: Int)\n"         # 11
            "val (p, q) = pair\n"                       # ok: destructuring
            "fun t(fn: (Int, Int) -> Unit) {}\n"        # ok: function type
            "val l = m.forEach { (k, v) -> k }\n"       # ok: lambda destructuring
            "if (a == b) foo()\n"                       # ok
        )
        self.assertEqual(self.only(src, "one-argument-per-line"), [1, 6, 7, 11])

    def test_no_explicit_invoke(self):
        self.assertEqual(self.only("val a = useCase.invoke(x)\nval b = onClick?.invoke()\n", "no-explicit-invoke"), [1])

    def test_prefer_function_reference(self):
        src = "val a = l.map { toEntity(it) }\nval b = x?.let { M.toEntity(it) }\nval c = l.map { e -> f(e) }\nval d = l.map { f(it, 1) }\n"
        self.assertEqual(self.only(src, "prefer-function-reference"), [1, 2, 3])

    def test_less_than_only(self):
        src = "val a = x > 0\nval b = x >= 0\nval c = 0 <= x && x < 10\nval d: List<Map<String, Int>> = l\nval e = l.map { it -> it }\nval f = \"a > b\"\n"
        self.assertEqual(self.only(src, "less-than-only"), [1, 2])

    def test_positive_condition(self):
        src = "val a = !isEmpty()\nval b = x != y\nval c = l!!.size\nval d = if (!ok) 1 else 2\n"
        self.assertEqual(self.only(src, "positive-condition"), [1, 4])

    def test_and_only_condition_is_a_candidate(self):
        found = check_style.block_checks(["val k = a || b"], ["val k = a || b"], "x")
        self.assertEqual([(f.rule, f.severity) for f in found], [("and-only-condition", "check")])

    def test_prefer_in_set_of(self):
        src = (
            'val a = hoge == "a" || hoge == "b" || hoge == "c"\n'   # 1
            "val b = s != Status.Done && s != Status.Canceled\n"    # 2: negated form
            "val c = k == 1 ||\n    k == 2\n"                      # 3: across lines
            "val d = x == 1 || x == 2 && ok\n"                     # && binds tighter: skipped
            'val e = s == null || s == ""\n'                        # null: skipped
            "val f = x == 1 || y == 2\n"                           # different subjects
            "val g = x.size() == 1 || x.size() == 2\n"            # 8
            "val h = x == 1 && x == 2\n"                           # not a set membership
        )
        self.assertEqual(self.only(src, "prefer-in-set-of"), [1, 2, 3, 8])

    def test_prefer_in_set_of_replaces_and_only_condition(self):
        src = 'val a = k == "a" || k == "b"\nval b = ok || k == "a" || k == "b"\nval c = k !in Finished\n'
        found = rules(src)
        self.assertEqual([line for r, line in found if r == "and-only-condition"], [2])
        self.assertEqual([line for r, line in found if r == "positive-condition"], [])

    def test_no_deep_if_nesting(self):
        src = (
            "fun f() {\n"
            "    if (a) {\n"
            "        if (b) {\n"
            "            if (c) {\n"          # 4: third level
            "                if (d) { x() }\n"  # deeper: reported once, at the third level
            "            }\n"
            "        } else {\n"
            "            list.forEach { if (e) { y() } }\n"  # 8: inside the else of the second level
            "        }\n"
            "    } else if (g) {\n"            # same level as the first if
            "        if (h) { if (i) { z() } }\n"   # 11: second and third level
            "    }\n"
            "    if (j) if (k) if (l) w()\n"  # no braces: not counted
            "}\n"
        )
        self.assertEqual(self.only(src, "no-deep-if-nesting"), [4, 8, 11])

    def test_two_levels_of_if_are_allowed(self):
        src = "fun f() {\n    if (a) {\n        if (b) { x() } else if (c) { y() } else { z() }\n    }\n    if (d) { if (e) { w() } }\n}\n"
        self.assertEqual(self.only(src, "no-deep-if-nesting"), [])

    def test_when_for_closed_types(self):
        src = "val a = if (s is S.A) 1 else 2\nval b = if (c == Color.Red) 1 else 2\nval c = if (x == Foo.bar()) 1 else 2\nval d = if (x == 1) 1 else 2\n"
        self.assertEqual(self.only(src, "when-for-closed-types"), [1, 2])

    def test_take_if_only_for_null(self):
        src = "val e = x.takeIf { ok }\nval f = x.takeIf { ok }?.let { use(it, 1) }\nval g = x.takeUnless { bad }\n"
        self.assertEqual(self.only(src, "take-if-only-for-null"), [2, 3])

    def test_no_crashing_collection_api(self):
        src = "val a = l.first()\nval b = l.firstOrNull()\nval c = l.first { ok(it) }\nval d = m.getValue(k)\nval e = l.find { ok(it) }\n"
        self.assertEqual(self.only(src, "no-crashing-collection-api"), [1, 3, 4])

    def test_no_crashing_collection_api_is_skipped_in_tests(self):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, "src", "test", "kotlin", "ASpec.kt")
            os.makedirs(os.path.dirname(path))
            with open(path, "w") as f:
                f.write("val a = l.first()\n")
            self.assertEqual([x.rule for x in check_style.check_file(path, path)], [])

    def test_duration_literal(self):
        src = "fun a() { delay(1000) }\nfun b() { delay(1.seconds) }\nval t = TimeUnit.SECONDS\nval u = Duration.ofSeconds(2)\nval timeoutMillis: Long = 5_000\nval count = 5\n"
        self.assertEqual(self.only(src, "duration-literal"), [1, 3, 4, 5])

    def test_operator_plus_minus(self):
        src = "fun Money.plus(o: Money): Money = this\noperator fun Money.minus(o: Money): Money = this\nfun Money.plusTax(): Money = this\n"
        self.assertEqual(self.only(src, "operator-plus-minus"), [1])

    def test_extract_private_functions(self):
        long_body = "".join(f"    step{i}()\n" for i in range(31))
        src = f"fun long() {{\n{long_body}}}\nfun short(): Int {{\n    return 1\n}}\nfun expr(): Int = listOf(1).sum()\n"
        self.assertEqual(self.only(src, "extract-private-functions"), [1])

    def test_no_pair_triple(self):
        src = "fun f(p: Pair<Int, Int>) {}\nval t = Triple(1, 2, 3)\nval m = mapOf(1 to 2)\n"
        self.assertEqual(self.only(src, "no-pair-triple"), [1, 2])

    def test_no_pair_triple_skips_preview_parameter_provider(self):
        src = (
            "class P : NamedPreviewParameterProvider<Int>(\n    \"a\" to 1,\n)\n"
            "abstract class NamedPreviewParameterProvider<T>(\n    private vararg val namesAndValues: Pair<String, T>,\n) : PreviewParameterProvider<T>\n"
        )
        self.assertEqual(self.only(src, "no-pair-triple"), [])

    def test_one_argument_per_line_ignores_type_arguments(self):
        src = (
            "fun f(\n    p: Pair<String, T>,\n    b: MutableList<Pair<String, T>>.() -> Unit,\n    c: (Map<String, Int>) -> Unit,\n) = 1\n"  # ok
            "fun g(p: Map<String, Int>, q: Int) = 1\n"   # 6
            "val x = if (a<b) f(a, b) else 0\n"          # 7
        )
        self.assertEqual(self.only(src, "one-argument-per-line"), [6, 7])

    def test_positive_condition_skips_toggle(self):
        src = "fun a() { expanded = !expanded }\nfun b() { state.on = !state.on }\nfun c() { x = !y }\nfun d() { if (!ok) x = !x }\n"
        self.assertEqual(self.only(src, "positive-condition"), [3, 4])

    def test_named_preview_parameter_provider(self):
        src = (
            "class A : PreviewParameterProvider<Int> {\n    override val values = sequenceOf(1)\n}\n"  # 1
            "class B : CollectionPreviewParameterProvider<Mode>(Mode.entries)\n"                      # 4
            "object C : Base(), PreviewParameterProvider<Int>\n"                                     # 5
            "class D<T>(\n    val a: Int,\n) : PreviewParameterProvider<T>\n"                         # 6
            "abstract class E<T> : PreviewParameterProvider<T>\n"                                    # ok
            "class F : NamedPreviewParameterProvider<Int>(\"a\" to 1)\n"                              # ok
            "class G : NamedCollectionPreviewParameterProvider<Mode>(collection = Mode.entries)\n"     # ok
            "class H(p: PreviewParameterProvider<Int>)\n"                                            # ok
            "fun dump(p: PreviewParameterProvider<*>) = 1\n"                                         # ok
        )
        self.assertEqual(self.only(src, "named-preview-parameter-provider"), [1, 4, 5, 6])

    def test_usecase_fun_interface(self):
        src = (
            "interface GetUserUseCase {\n    suspend operator fun invoke(): User\n}\n"
            "fun interface SaveUseCase { suspend operator fun invoke(): Boolean }\n"
            "class MockSaveUseCase : SaveUseCase { override suspend fun invoke() = false }\n"
            "val MockSave = SaveUseCase { false }\n"
            "class SaveUseCaseImpl(private val repo: Repo) : SaveUseCase { override suspend fun invoke() = true }\n"
        )
        self.assertEqual(self.only(src, "usecase-fun-interface"), [1, 5])

    def test_star_import(self):
        self.assertEqual(rules("import kotlin.math.*\n"), [("no-star-import", 1)])

    def test_file_length(self):
        self.assertEqual(rules("val a = 1\n" * 301), [("file-long", 1)])
        self.assertEqual(rules("val a = 1\n" * 501), [("file-too-long", 1)])

    def test_char_literal_quote(self):
        self.assertEqual(rules("val c = '\"'\nval t = x as String\n"), [("no-unsafe-cast", 2)])

    def test_diff_mode_reports_only_added_lines(self):
        with tempfile.TemporaryDirectory() as repo:
            def git(*a):
                subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True)
            git("init", "-q")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "t")
            path = os.path.join(repo, "A.kt")
            with open(path, "w") as f:
                f.write("val a = x!!\n")
            git("add", ".")
            git("commit", "-qm", "base")
            with open(path, "a") as f:
                f.write("val b = y!!\n")
            out = subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(__file__), "check_style.py"),
                 "--diff", "HEAD", "--repo", repo],
                capture_output=True, text=True, check=True,
            ).stdout
            self.assertIn("A.kt:2:", out)
            self.assertNotIn("A.kt:1:", out)

    def test_rules_have_valid_frontmatter_and_cover_script_ids(self):
        rules = check_style.load_rules()
        ids = {i for r in rules for i in (r["id"], *r["aliases"])}
        for r in rules:
            self.assertTrue(set(r["tags"]) <= {"general", "compose", "test", "library"}, r["path"])
            self.assertIn(r["detect"], {"script", "candidate", "review"}, r["path"])
            self.assertTrue(r["summary"], r["path"])
            self.assertEqual(os.path.basename(r["path"]), r["id"] + ".md")
        script_ids = {rule for rule, _, _ in check_style.RULES_ON_CODE} | {
            "no-std-precondition", "no-newline-concat", "file-long", "file-too-long", "final-newline",
            "no-else-on-sealed-when", "launched-effect-without-suspend",
        }
        self.assertEqual(script_ids - ids, set())

    def test_tags_and_rules_to_read(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "lib", "src", "test", "kotlin"))
            open(os.path.join(root, "settings.gradle.kts"), "w").close()
            with open(os.path.join(root, "lib", "build.gradle.kts"), "w") as f:
                f.write("kotlin { explicitApi() }\n")
            ui = os.path.join(root, "lib", "Ui.kt")
            with open(ui, "w") as f:
                f.write("import androidx.compose.runtime.Composable\nLaunchedEffect(Unit) {\n    log()\n}\n")
            test = os.path.join(root, "lib", "src", "test", "kotlin", "ASpec.kt")
            with open(test, "w") as f:
                f.write("class ASpec\n")
            self.assertEqual(check_style.detect_tags([ui], False), ["general", "compose", "library"])
            self.assertEqual(check_style.detect_tags([test], False), ["general", "test", "library"])

            findings = check_style.check_file(ui, ui)
            read = {os.path.basename(p) for p in check_style.rules_to_read(
                check_style.load_rules(), ["general", "compose"], findings)}
            self.assertIn("launched-effect-without-suspend.md", read)  # candidate that fired
            self.assertIn("named-arguments.md", read)  # review rule for general
            self.assertNotIn("no-else-on-sealed-when.md", read)  # candidate that did not fire
            self.assertNotIn("no-unsafe-cast.md", read)  # script rule: the message is enough
            self.assertNotIn("kotest-free-spec.md", read)  # test tag not present
            self.assertNotIn("kdoc-public.md", read)  # library tag not present

    def test_show_rules_prints_bodies_without_frontmatter(self):
        with tempfile.NamedTemporaryFile("w", suffix=".kt", delete=False) as f:
            f.write("val a = 1\n")
        try:
            out = subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(__file__), "check_style.py"), "--show-rules", f.name],
                capture_output=True, text=True, check=True,
            ).stdout
        finally:
            os.unlink(f.name)
        self.assertIn("# named-arguments", out)
        self.assertNotIn("detect: review", out)
        self.assertNotIn("READ ", out)

    def test_empty_lambda_reason(self):
        src = (
            "fun f() {}\n"                                              # declaration: ok
            "val a = run {}\n"                                          # 2
            "val b = run { /* The spec ignores taps here */ }\n"        # ok
            "val c = run { /* no-op */ }\n"                             # 4
            "fun g() { if (x) {} }\n"                                   # if block: ok
        )
        self.assertEqual(self.only(src, "empty-lambda-reason"), [2, 4])

    def test_let_null_check(self):
        src = (
            "fun f() {\n"
            "    user?.let { show(user = it) }\n"                       # 2: candidate
            "    user?.let { show(user = it) } ?: run { empty() }\n"    # 3: error only
            "    val n = user?.let { it.name }\n"                       # expression: ok
            "}\n"
        )
        self.assertEqual(self.only(src, "let-null-check"), [2, 3])

    def test_no_println(self):
        src = "fun f() {\n    println(\"x\")\n    logger.print(x)\n    e.printStackTrace()\n}\n"
        self.assertEqual(self.only(src, "no-println"), [2, 4])

    def test_minimal_visibility_constructor(self):
        src = "class A private constructor(val x: Int)\nclass B internal constructor(val x: Int)\n"
        self.assertEqual(self.only(src, "minimal-visibility"), [2])

    def test_no_callback_default(self):
        src = (
            "fun A(onClick: () -> Unit = {}) = 1\n"                     # 1
            "fun B(onLong: (() -> Unit)? = null) = 1\n"                 # 2
            "fun C(block: Scope.() -> Unit = {}) = 1\n"                 # DSL: ok (empty lambda instead)
            "fun D(map: Map<String, Int> = emptyMap()) = 1\n"           # ok
            "private val Empty: () -> Unit = { /* the empty state of a slot */ }\n"  # a property, not a parameter: ok
            "class E(\n    val onClick: () -> Unit = {},\n)\n"           # 7
            "class F(val onClick: () -> Unit = {})\n"                   # 9
        )
        self.assertEqual(self.only(src, "no-callback-default"), [1, 2, 7, 9])
        self.assertEqual(self.only(src, "empty-lambda-reason"), [3])

    def test_preview_root(self):
        src = (
            "@Preview\n@Composable\nprivate fun A() = PreviewRoot {\n    Card()\n}\n"          # ok
            "@PreviewLightDark\n@Composable\nprivate fun B() {\n    Card()\n}\n"               # 8
            "@Preview\n@Composable\nprivate fun C() = PreviewRoot {\n    AppTheme {\n        Card()\n    }\n}\n"  # 14
            "@Preview\nannotation class MyPreviews\n"                                             # ok
            "@Preview\n@Composable\nprivate fun D(\n    @PreviewParameter(P::class) p: Param,\n) = MyButtonPreviewTemplate(\n    parameter = p,\n)\n"  # ok
        )
        self.assertEqual(self.only(src, "preview-root"), [8, 14])

    def test_state_flag_with_nullables_is_a_candidate(self):
        src = (
            "data class A(\n    val isLoading: Boolean = true,\n    val items: List<Item>? = null,\n    val error: String? = null,\n)\n"  # 1
            "data class B(val isFavorite: Boolean, val name: String)\n"   # no nullable: ok
            "data class C(val note: String?, val count: Int)\n"           # no flag: ok
            "class D(val isOpen: Boolean, val onClose: (() -> Unit)?)\n"  # 8
        )
        self.assertEqual(self.only(src, "state-as-sealed-interface"), [1, 8])

    def test_dispatch_function_is_a_candidate(self):
        src = (
            "fun dispatch(action: UiAction) {\n    when (action) {\n        is UiAction.A -> a()\n    }\n}\n"  # 1
            "fun label(kind: Kind): String = when (kind) {\n    Kind.A -> \"a\"\n}\n"                           # maps to a value: ok
            "fun f(a: Kind, b: Int) = when (a) {\n    else -> 1\n}\n"                                           # two parameters: ok
            "fun g(a: Kind) {\n    when (other) {\n        else -> 1\n    }\n}\n"                               # another subject: ok
        )
        self.assertEqual(self.only(src, "prefer-function-over-sealed-dispatch"), [1])

    def test_preview_fixed_values_are_candidates(self):
        src = (
            "@Preview\n@Composable\nprivate fun A() = PreviewRoot {\n"
            "    MyButton(\n"
            "        text = \"Click me\",\n"
            "        enabled = true,\n"
            "        size = ButtonSize.Medium,\n"
            "        padding = 8.dp,\n"
            "        onClick = event(name = \"onClick\"),\n"
            "        label = stringParameter(default = \"a\", name = \"label\"),\n"
            "    )\n}\n"
            "@Preview\n@Composable\nprivate fun B() = PreviewRoot {\n"
            "    MyButton(\n        text = stringParameter(default = \"x\"),\n    )\n}\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".kt", delete=False) as f:
            f.write(src)
        try:
            found = [x for x in check_style.check_file(f.name, f.name) if x.rule == "preview-root"]
        finally:
            os.unlink(f.name)
        self.assertEqual([(f.line, f.severity) for f in found], [(3, "check")])
        self.assertIn('text = "Click me", enabled = true, size = ButtonSize.Medium, padding = 8.dp.', found[0].message)

    def test_ja_ascii_space(self):
        src = (
            "// Kotlinのコード\n"        # 1
            "val a = \"3件\"\n"           # 2
            "val b = \"3 件\"\n"          # ok
            "class 日本語Name\n"          # identifier: ok
        )
        self.assertEqual(self.only(src, "ja-ascii-space"), [1, 2])

    def test_android_config_object(self):
        src = (
            "android {\n"
            "    compileSdk = 36\n"                          # 2
            "    minSdk = AndroidConfig.MinSdk\n"            # ok
            "}\n"
            "kotlin { jvmToolchain(17) }\n"                  # 5
            "object AndroidConfig {\n"
            "    const val MinSdk = 24\n"                    # ok
            "    val JvmTarget = JvmTarget.JVM_17\n"         # ok: the config object itself
            "}\n"
        )
        self.assertEqual(self.only(src, "android-config-object"), [2, 5])

    def test_every_rule_has_a_category(self):
        rules_ = check_style.load_rules()
        self.assertTrue(all(r["category"] in check_style.CATEGORIES for r in rules_))
        # Every category is used, so the docs never show an empty section.
        self.assertEqual({r["category"] for r in rules_}, set(check_style.CATEGORIES))

    def test_coroutine_scope_name(self):
        src = (
            "val scope = rememberCoroutineScope()\n"
            "class A(private val scope: CoroutineScope)\n"
            "fun f(scope: CoroutineScope) {}\n"
            "var scope = CoroutineScope(Dispatchers.IO)\n"
            "val scope = MainScope()\n"
            "val coroutineScope = rememberCoroutineScope()\n"
            "fun g(applicationScope: CoroutineScope, scope: Scope) {}\n"
            "val scope = getKoin().createScope(id)\n"
            "val x = viewModel.scope\n"
        )
        self.assertEqual(self.only(src, "coroutine-scope-name"), [1, 2, 3, 4, 5])

    def test_cache_class_name(self):
        flagged = (
            "class UserCache : Cache<User>\n"
            "internal class UserCacheImpl @Inject constructor() : UserCache\n"
            "object UserCache\n"
            "class BitmapLruCache : LruCache<String, Bitmap>(100)\n"
            "class ProfileCacheManager\n"
            "class ChatRoomCache\n"
        )
        self.assertEqual(self.only(flagged, "cache-class-name"), [1, 2, 3, 4, 5, 6])
        allowed = (
            "interface UserCache\n"
            "abstract class UserCache\n"
            "data class UserCache(val user: User)\n"
            "class InMemoryUserCache : UserCache\n"
            "class UserInMemoryCache : UserCache\n"
            "class StorageUserCache(private val file: File) : UserCache\n"
            "class DiskUserCache : UserCache\n"
            "class FakeUserCache : UserCache\n"
            "class CachedUserRepository(private val userCache: UserCache)\n"
            "class CacheKey\n"
            "val userCache: UserCache = object : UserCache {}\n"
        )
        self.assertEqual(self.only(allowed, "cache-class-name"), [])

    def test_cache_class_name_is_a_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "UserCacheImpl.kt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("class UserCacheImpl : UserCache\n")
            found = [x for x in check_style.check_file(path, path) if x.rule == "cache-class-name"]
        self.assertEqual([x.severity for x in found], ["check"])

    def test_invoke_on_completion_callbacks(self):
        src = (
            "val a = launch { work() }.invokeOnCompletion { e ->\n"   # 1
            "    if (e == null) done() else fail(e)\n"
            "}\n"
            "job.invokeOnCompletion {\n"                              # 4
            "    if (it != null) fail(it)\n"
            "}\n"
            "job.invokeOnCompletion { cause ->\n"                     # 7
            "    when (cause) { null -> done()\n is CancellationException -> Unit\n else -> fail(cause) }\n"
            "}\n"
            "job.invokeOnCompletion { file.close() }\n"               # ok: no branch on the cause
            "job.invokeOnCompletion { _ -> if (x == null) done() }\n"  # ok: cause is ignored
            "job.invokeOnCompletion(\n"                               # ok: the extension
            "    onSuccess = { done() },\n"
            "    onCancel = { /* closed */ },\n"
            "    onFailure = { fail(it) },\n"
            ")\n"
        )
        self.assertEqual(self.only(src, "invoke-on-completion-callbacks"), [1, 4, 7])

    def test_invoke_on_completion_extension_itself_is_allowed(self):
        src = (
            "fun Job.invokeOnCompletion(\n"
            "    onSuccess: () -> Unit,\n"
            "    onCancel: (CancellationException) -> Unit,\n"
            "    onFailure: (Throwable) -> Unit,\n"
            "): DisposableHandle = invokeOnCompletion { cause ->\n"
            "    if (cause == null) onSuccess() else onFailure(cause)\n"
            "}\n"
        )
        self.assertEqual(self.only(src, "invoke-on-completion-callbacks"), [])

    def test_no_redundant_suffix(self):
        src = (
            "class PriceValue(val v: Int)\n"              # 1
            "fun getOrCreateCacheIfNeeded() = 1\n"        # 2
            "val rawValue = 1\n"                          # ok
            "operator fun getValue() = 1\n"               # ok
        )
        self.assertEqual(self.only(src, "no-redundant-suffix"), [1, 2])

    def test_extension_file_name(self):
        def run(name, body):
            d = tempfile.mkdtemp()
            p = os.path.join(d, name)
            with open(p, "w") as f:
                f.write(body)
            return [f.rule for f in check_style.check_file(p, name) if f.rule == "extension-file-name"]
        ext_only = "fun String.foo(): Int = 1\nval Int.bar: Int get() = 1\n"
        self.assertEqual(run("StringExtensions.kt", ext_only), ["extension-file-name"])
        self.assertEqual(run("StringUtil.kt", ext_only), ["extension-file-name"])
        self.assertEqual(run("StringExt.kt", ext_only), [])
        self.assertEqual(run("FooExtension.kt", "class FooExtension\n"), [])

    def test_unused_after_change(self):
        d = tempfile.mkdtemp()
        def git(*a):
            subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
        git("init", "-q", "-b", "main")
        p = os.path.join(d, "A.kt")
        with open(p, "w") as f:
            f.write("fun helper(): Int = 1\nfun keep(): Int = 2\nfun main() {\n    helper()\n    keep()\n}\n")
        git("add", "-A")
        git("-c", "user.email=a@b", "-c", "user.name=a", "commit", "-qm", "init")
        with open(p, "w") as f:
            f.write("fun helper(): Int = 1\nfun keep(): Int = 2\nfun main() {\n    keep()\n}\n")
        found = [(f.rule, f.line) for f in check_style.unused_after_change("HEAD", d)]
        self.assertEqual(found, [("unused-after-change", 1)])

    def test_all_warnings_as_errors(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, ".git"))
        with open(os.path.join(d, "settings.gradle.kts"), "w") as f:
            f.write("")
        src = os.path.join(d, "A.kt")
        with open(src, "w") as f:
            f.write("val a = 1\n")
        self.assertEqual([f.rule for f in check_style.warnings_as_errors_findings([src])], ["all-warnings-as-errors"])
        with open(os.path.join(d, "build.gradle.kts"), "w") as f:
            f.write("kotlin { compilerOptions { allWarningsAsErrors = true } }\n")
        self.assertEqual(check_style.warnings_as_errors_findings([src]), [])

    def test_usage_error(self):
        proc = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "check_style.py")],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("ERROR", proc.stderr)


if __name__ == "__main__":
    unittest.main()
