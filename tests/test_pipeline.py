import ast
import tempfile
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from detect import MARKERS, detect
from manifest import SCHEMA, read_manifest, validate
from render_dag import render
from validate_dockerfile import validate_dockerfile


class DetectionTests(unittest.TestCase):
    def test_find_each_type_from_root_markers(self):
        for kind, markers in MARKERS.items():
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for marker in markers:
                    file = root / marker
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.touch()
                self.assertEqual(detect(root), kind)

    def test_report_all_matching_types(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "dbt_project.yml").touch()
            (root / "main.ipynb").touch()
            with self.assertRaisesRegex(ValueError, "dbt, notebook"):
                detect(root)

    def test_python_needs_both_markers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "requirements.txt").touch()
            (root / "main.ipynb").mkdir()
            with self.assertRaisesRegex(ValueError, "aucun"):
                detect(root)


class ManifestTests(unittest.TestCase):
    def test_schema_is_valid(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_cron_and_defaults(self):
        manifest = validate({"schedule": "  0 6 * * MON-FRI  "})
        self.assertEqual(manifest, {
            "schedule": "0 6 * * MON-FRI",
            "retries": 0,
            "retry_delay_minutes": 5,
            "timeout_minutes": 60,
            "env": {},
        })

    def test_uses_the_subjects_integer_ranges(self):
        manifest = validate({"schedule": "*/15 * * * *", "retries": 12, "timeout_minutes": 1500})
        self.assertEqual(manifest["retries"], 12)
        self.assertEqual(manifest["timeout_minutes"], 1500)

    def test_refuses_invalid_manifests(self):
        base = {"schedule": "0 6 * * *"}
        invalid = (
            None, {}, {"schedule": "99 6 * * *"},
            {**base, "retries": True}, {**base, "timeout_minutes": 0},
            {**base, "retry_delay_minutes": -1}, {**base, "env": {"PORT": 8080}},
        )
        for data in invalid:
            with self.subTest(manifest=data), self.assertRaises(ValueError):
                validate(data)

    def test_yaml_strings_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "kraken.yml"
            path.write_text('schedule: "@daily"\nenv:\n  ON: off\n', encoding="utf-8")
            self.assertEqual(validate(read_manifest(path))["env"], {"ON": "off"})
            path.write_text('schedule: "@daily"\nschedule: "@hourly"\n', encoding="utf-8")
            with self.assertRaises(yaml.YAMLError):
                read_manifest(path)

    def test_dag_embeds_image_and_literal_environment(self):
        commit = "a" * 40
        image = f"ghcr.io/team/job:{commit}@sha256:{'b' * 64}"
        values = {"TEXT": " l'été {{ ds }} "}
        source = render({"schedule": "@daily", "env": values}, "job", image, commit, "dev")
        tree = ast.parse(source)
        operator = tree.body[-1].body[0].value
        arguments = {kw.arg: kw.value for kw in operator.keywords}
        self.assertEqual(ast.literal_eval(arguments["image"]), image)
        self.assertEqual(arguments["environment"].func.id, "literal")
        self.assertEqual(ast.literal_eval(arguments["environment"].args[0]), values)


class DockerfileTests(unittest.TestCase):
    def test_accepts_the_correct_image_with_an_alias(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Dockerfile"
            path.write_text("# job\n\nfrom ghcr.io/team/kraken-python:latest AS job\n", encoding="utf-8")
            validate_dockerfile(path, "Team", "python")

    def test_refuses_a_mismatched_base_image(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Dockerfile"
            path.write_text("FROM ghcr.io/team/kraken-dbt\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "kraken-python"):
                validate_dockerfile(path, "team", "python")
