"""Table visibility is presentation-only; zeros and false flags remain valid."""
from dataclasses import asdict
import unittest
from signalstudio.table_view import TablePreferences, unavailable


class TablePreferencesTests(unittest.TestCase):
    def test_unavailable_and_nonfinite_values_are_hidden_by_default(self):
        settings=TablePreferences()
        for value in (None,float('nan'),float('inf'),float('-inf'),'N/A','N/A (insufficient support)'):
            self.assertTrue(unavailable(value));self.assertFalse(settings.accepts('a',value))
        for value in (0,0.,False,True,-1.,'Ready'):
            self.assertFalse(unavailable(value));self.assertTrue(settings.accepts('a',value))

    def test_explicit_selection_can_be_empty_without_deleting_metrics(self):
        metrics={'peak':1.,'zero':0,'unknown':None};original=metrics.copy()
        settings=TablePreferences(True,['zero','unknown'])
        self.assertEqual({k:v for k,v in metrics.items() if settings.accepts(k,v)},{'zero':0})
        self.assertEqual(metrics,original)
        self.assertFalse(TablePreferences(selected_keys=[]).accepts('zero',0))
        self.assertTrue(TablePreferences(False).accepts('unknown',None))

    def test_session_roundtrip_and_legacy_default(self):
        expected=TablePreferences(False,['a','b'])
        self.assertEqual(TablePreferences.from_dict(asdict(expected)),expected)
        self.assertEqual(TablePreferences.from_dict({}),TablePreferences())
        self.assertIsNone(TablePreferences.from_dict({'selected_keys':'invalid'}).selected_keys)


if __name__=='__main__':unittest.main()
