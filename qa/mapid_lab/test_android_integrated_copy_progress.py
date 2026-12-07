"""Presentation only: progress never changes transport scope or receipts."""
import unittest

from qa.mapid_lab.android_integrated_copy_progress import copy_progress


class CopyProgress(unittest.TestCase):
    def test_percent_is_byte_weighted_and_rate_limited(self):
        times=iter([0,0,2,9,10,18])
        lines=[]
        report=copy_progress("Copiando",{"large":{"size":90},"small":{"size":10}},
                             ["large","small","marker-not-in-inventory"],emit=lines.append,now=lambda:next(times))
        report("large",30)
        report("large",40)
        report("large",90)
        report("small",8)
        report("small",10)
        self.assertEqual(lines,["Copiando: arquivo 1/2, 30% dos dados.",
                                "Copiando: arquivo 1/2, 90% dos dados.",
                                "Copiando: arquivo 2/2, 99% dos dados."])

    def test_ignores_invalid_callbacks_and_never_reports_backward(self):
        count=[0]
        lines=[]
        report=copy_progress("Copiando",{"a":{"size":10},"b":{"size":10}},["a","b"],emit=lines.append,
                             now=lambda:count[0])
        report("b",1)
        count[0]=10
        report("a",9)
        report("b",11)
        report("unknown",0)
        report("b",2)
        self.assertEqual(lines,["Copiando: arquivo 2/2, 55% dos dados.","Copiando: arquivo 2/2, 60% dos dados."])
