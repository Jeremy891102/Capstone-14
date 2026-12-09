import importlib.util
import unittest
from pathlib import Path


class ScheduleTest(unittest.TestCase):
    def test_monitor_checks_the_new_controller_path(self):
        source = Path(__file__).with_name('finish.py').read_text()
        self.assertIn("b'qwen32_smallfirst_20261209/controller.py'", source)

    def test_driver_uses_plan_order_instead_of_original_dataset_order(self):
        path = Path(__file__).with_name('batch_driver.py')
        spec = importlib.util.spec_from_file_location('driver', path)
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        work = [{'request': {'report_id': rid}} for rid in ['large', 'small', 'kept']]
        selected = driver.scheduled_work(work, ['small', 'large'])
        self.assertEqual([x['request']['report_id'] for x in selected], ['small', 'large'])
        with self.assertRaises(AssertionError):
            driver.scheduled_work(work, ['small', 'small'])
        with self.assertRaises(AssertionError):
            driver.scheduled_work(work, ['missing'])


if __name__ == '__main__':
    unittest.main()
