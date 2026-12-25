import contextlib
import io
import json
import pathlib
import tempfile
import unittest

from tokencost.cli import main
from tokencost.parser import iter_file_records, record_from_object, walk_records
from tokencost.pricing import cost_for_model, normalize_model, resolve_prices
from tokencost.report import summarize, total_of


def _write(dirpath: pathlib.Path, name: str, content: str) -> pathlib.Path:
    p = dirpath / name
    p.write_text(content, encoding="utf-8")
    return p


class ParserTests(unittest.TestCase):
    def test_openai_response(self):
        obj = {
            "id": "chatcmpl-1",
            "model": "gpt-4o-2024-08-06",
            "choices": [],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        }
        rec = record_from_object(obj)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.model, "gpt-4o-2024-08-06")
        self.assertEqual((rec.prompt_tokens, rec.completion_tokens), (100, 50))
        self.assertEqual(rec.total_tokens, 150)

    def test_anthropic_style_usage_names(self):
        rec = record_from_object(
            {"model": "claude-sonnet-4", "usage": {"input_tokens": 7, "output_tokens": 3}}
        )
        self.assertEqual((rec.prompt_tokens, rec.completion_tokens), (7, 3))

    def test_flat_record(self):
        rec = record_from_object(
            {"model": "gpt-4o-mini", "prompt_tokens": 10, "completion_tokens": 5}
        )
        self.assertEqual((rec.prompt_tokens, rec.completion_tokens), (10, 5))

    def test_walk_nested_json(self):
        data = {
            "items": [
                {"response": {"model": "gpt-4o", "usage": {"prompt_tokens": 1, "completion_tokens": 2}}},
                {"meta": {"ok": True}},
            ]
        }
        recs = list(walk_records(data))
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].prompt_tokens, 1)

    def test_jsonl_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = _write(
                pathlib.Path(d),
                "log.jsonl",
                '{"model":"gpt-4o","usage":{"prompt_tokens":10,"completion_tokens":5}}\n'
                '{"model":"gpt-4o-mini","usage":{"prompt_tokens":2,"completion_tokens":1}}\n',
            )
            recs = list(iter_file_records(p))
            self.assertEqual(len(recs), 2)
            self.assertEqual([r.model for r in recs], ["gpt-4o", "gpt-4o-mini"])

    def test_invalid_jsonl_reports_line_number(self):
        with tempfile.TemporaryDirectory() as d:
            p = _write(pathlib.Path(d), "bad.jsonl", '{"model":"gpt-4o"}\nnot-json\n')
            with self.assertRaises(ValueError) as ctx:
                list(iter_file_records(p))
            self.assertIn(":2:", str(ctx.exception))


class PricingTests(unittest.TestCase):
    def test_normalize_model(self):
        self.assertEqual(normalize_model("openai/GPT-4o"), "gpt-4o")
        self.assertEqual(normalize_model("  gpt-4o-mini "), "gpt-4o-mini")

    def test_prefix_match_and_cost(self):
        prices = resolve_prices({"gpt-4o": [2.5, 10.0], "gpt-4o-mini": [0.15, 0.6]})
        cost = cost_for_model("gpt-4o-2024-08-06", 1_000_000, 1_000_000, prices)
        self.assertAlmostEqual(cost, 12.5)

    def test_custom_price_formats(self):
        prices = resolve_prices({"m1": {"input": 1, "output": 2}, "m2": [3, 4]})
        self.assertEqual(prices["m1"], (1.0, 2.0))
        self.assertEqual(prices["m2"], (3.0, 4.0))

    def test_unknown_model_has_no_cost(self):
        prices = resolve_prices({})
        self.assertIsNone(cost_for_model("totally-unknown-model", 10, 10, prices))


class ReportTests(unittest.TestCase):
    def test_summarize_and_total(self):
        records = [
            record_from_object({"model": "gpt-4o", "usage": {"prompt_tokens": 1000, "completion_tokens": 500}}),
            record_from_object({"model": "openai/gpt-4o", "usage": {"prompt_tokens": 1000, "completion_tokens": 500}}),
            record_from_object({"model": "mystery", "usage": {"prompt_tokens": 1, "completion_tokens": 1}}),
        ]
        prices = resolve_prices({"gpt-4o": [2.5, 10.0]})
        summaries, unpriced = summarize(records, prices)
        self.assertEqual([s.model for s in summaries], ["gpt-4o", "mystery"])
        self.assertEqual(unpriced, {"mystery"})
        gpt4o = summaries[0]
        self.assertEqual(gpt4o.calls, 2)
        self.assertEqual(gpt4o.prompt_tokens, 2000)
        # 2000/1e6*2.5 + 1000/1e6*10 = 0.005 + 0.01 = 0.015
        self.assertAlmostEqual(gpt4o.cost, 0.015)
        total = total_of(summaries)
        self.assertEqual(total.calls, 3)
        self.assertAlmostEqual(total.cost, 0.015)


class CliTests(unittest.TestCase):
    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_json_output_with_custom_prices(self):
        with tempfile.TemporaryDirectory() as d:
            usage = _write(
                pathlib.Path(d),
                "usage.json",
                json.dumps({"model": "gpt-4o", "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 0}}),
            )
            prices = _write(pathlib.Path(d), "prices.json", json.dumps({"gpt-4o": [1.0, 2.0]}))
            code, out, err = self._run(["report", str(usage), "--prices", str(prices), "--json"])
            self.assertEqual(code, 0)
            data = json.loads(out)
            self.assertAlmostEqual(data["total"]["cost_usd"], 1.0)
            self.assertEqual(data["models"][0]["model"], "gpt-4o")
            self.assertEqual(err, "")

    def test_csv_output(self):
        with tempfile.TemporaryDirectory() as d:
            usage = _write(
                pathlib.Path(d),
                "usage.json",
                json.dumps({"model": "gpt-4o", "usage": {"prompt_tokens": 1, "completion_tokens": 1}}),
            )
            code, out, _ = self._run(["report", str(usage), "--csv"])
            self.assertEqual(code, 0)
            lines = out.strip().splitlines()
            self.assertEqual(lines[0], "model,calls,prompt_tokens,completion_tokens,cost_usd")
            self.assertTrue(lines[-1].startswith("TOTAL,1,1,1,"))

    def test_budget_exceeded_returns_2(self):
        with tempfile.TemporaryDirectory() as d:
            usage = _write(
                pathlib.Path(d),
                "usage.json",
                json.dumps({"model": "gpt-4o", "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 0}}),
            )
            prices = _write(pathlib.Path(d), "prices.json", json.dumps({"gpt-4o": [1.0, 2.0]}))
            code, _, err = self._run(
                ["report", str(usage), "--prices", str(prices), "--budget", "0.5"]
            )
            self.assertEqual(code, 2)
            self.assertIn("超过预算", err)

    def test_missing_file_returns_1(self):
        code, _, err = self._run(["report", "no-such-file.jsonl"])
        self.assertEqual(code, 1)
        self.assertIn("错误", err)


if __name__ == "__main__":
    unittest.main()
