from unittest import TestCase

from qa.mapid_lab.android_joiplay_sos_retry_plan import exact_sos_failure

LOG=b"""
[2026-12-07 20:24:35 -0300]
[Pokemon Essentials version 21.1]
Exception: RuntimeError
Message: Field 'SLOWBRO' is not a positive integer or 0.
File PBS/pokemon.txt, section SLOWPOKE, key ConditionalSOS
SHELLDER,Water,SLOWBRO,Land,SLOWKING,Land
Backtrace:
[v21.1 Hotfixes] Compiler bug fixes.rb:16:in `cast_csv_value'
"""


class RetryEvidence(TestCase):
    def test_observed_crcrlf_error(self):
        exact_sos_failure(LOG.replace(b"\n",b"\r\r\n"))

    def test_does_not_restart_an_unrelated_failure(self):
        for data in (LOG.replace(b"ConditionalSOS",b"Moves"),LOG.replace(b"SLOWKING",b"EEVEE"),
                     LOG+b"\n[2026-12-07 20:28:00 -0300]\nException: StopIteration\n"):
            with self.assertRaises(ValueError):
                exact_sos_failure(data)
