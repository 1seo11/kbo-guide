import unittest
from build_play_scores import two_strike_opportunity,innings_outs,long_outing_credit,adjusted_points,ops

class PlayScoreTests(unittest.TestCase):
    def test_two_strike_pre_pitch_not_post_pitch(self):
        self.assertEqual(two_strike_opportunity([(1,'스트라이크'),(2,'안타')]),(False,None))
        self.assertEqual(two_strike_opportunity([(1,'스트라이크'),(2,'파울'),(3,'1루타')]),(True,None))
        self.assertEqual(two_strike_opportunity([(1,'파울'),(2,'파울'),(3,'파울'),(4,'볼'),(5,'홈런')]),(True,None))

    def test_missing_and_terminal_sequences_rejected(self):
        self.assertIsNone(two_strike_opportunity([(2,'볼'),(3,'안타')])[0])
        self.assertIsNone(two_strike_opportunity([(1,'스트라이크'),(3,'안타')])[0])
        self.assertIsNone(two_strike_opportunity([(1,'알수없음'),(2,'안타')])[0])
        self.assertIsNone(two_strike_opportunity([(1,'스트라이크'),(2,'스트라이크'),(3,'번트파울'),(4,'안타')])[0])

    def test_fractional_innings_are_outs_not_decimals(self):
        self.assertEqual(innings_outs('6 2/3'),20)
        self.assertEqual(innings_outs('1/3'),1)
        self.assertEqual(innings_outs('7'),21)
        with self.assertRaises(ValueError):innings_outs('6.2')
        r={'weight':3,'start_outs':18,'full_bonus_outs':21}
        self.assertEqual(long_outing_credit(20,r),2)
        self.assertEqual(long_outing_credit(27,r),3)
        self.assertEqual(long_outing_credit(15,r),0)

    def test_above_average_and_shrinkage(self):
        self.assertEqual(adjusted_points(25,100,.25,1.5,50),0)
        self.assertEqual(adjusted_points(35,100,.25,1.5,50),10)
        self.assertIsNone(adjusted_points(0,0,.25,1.5,50))
        self.assertLess(adjusted_points(1,10,.25,1.5,50),0)

if __name__=='__main__':unittest.main()
