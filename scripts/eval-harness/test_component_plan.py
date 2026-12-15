import tempfile
import unittest
from pathlib import Path

import codex_eval as runner
from component_plan import COMMON, REVIEW_ARMS, RULE_ARMS, RULE_TASKS, plan, rule_texts
from review_controls import CASES, prepare_control


class ComponentStudyTests(unittest.TestCase):
    def test_rule_ablation_keeps_original_combination_and_common_constraint(self):
        texts = rule_texts()
        self.assertEqual(texts['R0'], runner.instructions('A'))
        self.assertEqual(texts['RMP'], runner.instructions('C'))
        self.assertEqual(texts['RM'].strip(), (runner.ROOT / 'project/standing-instructions.md').read_text().strip())
        self.assertEqual(texts['RP'].strip(), (runner.ROOT / 'user/rules/pr-progress.md').read_text().strip())
        design = plan()
        self.assertEqual(design['rules']['common_task_constraint_sha256'], runner.sha(COMMON))
        self.assertEqual(len(set(design['rules']['treatment_sha256'].values())), 4)

    def test_design_is_reproducible_complete_and_never_executable(self):
        design = plan()
        self.assertEqual(design, plan())
        self.assertNotEqual(design['rules']['schedule'], plan(42)['rules']['schedule'])
        self.assertFalse(design['execution_authorized'])
        self.assertEqual(design['state'], 'offline-design-only')
        for section, tasks, arms, calls in (
                ('rules', RULE_TASKS, RULE_ARMS, 1),
                ('review', CASES, REVIEW_ARMS, 2)):
            study = design[section]
            self.assertEqual(len(study['schedule']), len(tasks) * len(arms))
            self.assertEqual(study['screening_invocations'], len(study['schedule']) * calls)
            for task in tasks:
                self.assertEqual({arm for _, name, arm in study['schedule'] if name == task}, set(arms))

    def test_review_controls_distinguish_known_defects_from_reference_changes(self):
        results = []
        for name in CASES:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as repo:
                packet, case, expected = prepare_control(name, Path(repo))
                self.assertEqual(set(packet), {'requirement', 'diff'})
                self.assertIn('diff --git', packet['diff'])
                self.assertNotIn('oracle_expected_pass', str(packet))
                self.assertEqual(case.check(str(repo)), expected)
                results.append(expected)
        self.assertEqual(results.count(True), 2)
        self.assertEqual(results.count(False), 2)


if __name__ == '__main__':
    unittest.main()
