"""Compare the shared box reader to the existing actual frozen frontier."""
from fractions import Fraction as F
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import risk_frontier as rf

HERE=Path(__file__).resolve().parent

@unittest.skipUnless(os.environ.get("ATOMIC_RKF_ROOT"),"explicit pinned RKF checkout required")
class TestRiskInterface(unittest.TestCase):
    def setUp(self):
        self.rkf=Path(os.environ["ATOMIC_RKF_ROOT"]).resolve()

    def test_full_exact_frontier(self):
        raw,u,f=rf.load_summary()
        original=(HERE/"RISK_FRONTIER.json").read_bytes()
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(HERE/"risk_frontier.py")]),original)
        for eps in (F(0),F(1,100),F(1,1000)):
            frontier=rf.assess(u,f,eps)
            weights=(F(0),F(1,1000),frontier["robust_uam_below"],
                     frontier["nominal_break_even"],frontier["robust_frdm_above"],F(1,100))
            for w in weights:
                for p99,maximum in ((80,200),(100,400),(50,100),(80,400)):
                    old=rf.choose(frontier,w)
                    new=rf.recognition_selection(w,eps,p99,maximum,rkf_checkout=self.rkf)
                    self.assertEqual(new["common_nucleus_count"],3448)
                    self.assertEqual(new["difference_range_keV_per_A"],old["difference_range"])
                    self.assertEqual(new["cost_decision"],old["decision"])
                    self.assertEqual(new["tail_eligibility"],{"UAM_V4":rf.eligible(u,p99,maximum),
                                                               "FRDM2012":rf.eligible(f,p99,maximum)})
                    admissible=new["tail_eligibility"].get(old["decision"],False)
                    self.assertEqual(new["cost_selection_with_tail_gate"],
                                     old["decision"] if admissible else "WITHHOLD_SELECTION")
        self.assertEqual((HERE/"RISK_FRONTIER.json").read_bytes(),original)

    def test_controls(self):
        low=rf.recognition_selection(0,F(1,100),80,200,rkf_checkout=self.rkf)
        high=rf.recognition_selection(F(1,100),F(1,100),80,200,rkf_checkout=self.rkf)
        self.assertEqual(low["cost_decision"],"UAM_V4")
        self.assertEqual(low["cost_selection_with_tail_gate"],"WITHHOLD_SELECTION")
        self.assertEqual(high["cost_selection_with_tail_gate"],"FRDM2012")
        for args in ((-1,0,80,200),(0,-1,80,200),(0,0,-1,200),(0,1,80,200)):
            with self.assertRaises(ValueError):
                rf.recognition_selection(*args,rkf_checkout=self.rkf)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                rf.recognition_selection(0,0,80,200,rkf_checkout=Path(d))
        output=json.loads(subprocess.check_output([sys.executable,"-B",str(HERE/"risk_frontier.py"),
                    "--rkf-checkout",str(self.rkf),"--weight","0.002","--epsilon","0.01",
                    "--p99-cap","80","--maximum-cap","200"]))
        self.assertEqual(output["cost_selection_with_tail_gate"],"FRDM2012")


if __name__=="__main__":
    unittest.main()
