import unittest
from build_identity_stage import uid,resolve_source,resolve_official_pitcher

class IdentityTests(unittest.TestCase):
    def test_names_do_not_define_identity(self):
        self.assertEqual(uid('123'),uid(123))
        self.assertNotEqual(uid('123'),uid('124'))

    def test_same_name_uses_game_side_and_role(self):
        lookup={('g',0,'batter','김민수'):{'1'},('g',1,'pitcher','김민수'):{'2'},('g',1,'batter','김민수'):{'3','4'}}
        self.assertEqual(resolve_source(lookup,'g',0,'batter','김민수'),'1')
        self.assertEqual(resolve_source(lookup,'g',1,'pitcher','김민수'),'2')
        self.assertIsNone(resolve_source(lookup,'g',1,'batter','김민수'))
        self.assertIsNone(resolve_source(lookup,'g',None,'batter','김민수'))
        self.assertIsNone(resolve_source(lookup,'other',0,'batter','김민수'))

    def test_alias_requires_verified_code_birth_and_side(self):
        rows=[{'role':'pitcher','side':0,'name':'과거이름','source_player_id':'123','birth':'19900101'}]
        official={'side':0,'name':'현재이름'}
        verified={'123':{'official_name':'현재이름','birth':'19900101'}}
        self.assertEqual(len(resolve_official_pitcher(rows,official,verified)[0]),1)
        self.assertFalse(resolve_official_pitcher(rows,official,{})[0])
        self.assertFalse(resolve_official_pitcher(rows,dict(official,side=1),verified)[0])
        self.assertFalse(resolve_official_pitcher(rows,official,{'123':{'official_name':'현재이름','birth':'19900102'}})[0])

if __name__=='__main__':unittest.main()
