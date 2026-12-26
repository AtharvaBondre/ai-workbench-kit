"""Subscription sign-in check: made-up replies shaped like real `claude auth status` output."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
PROFILE={'kind':'subscription','email':'person@example.com','organization_id':'org-example'}
# Field names as printed by Claude Code 2.1.325; every value is invented.
SIGNED_IN={'loggedIn':True,'authMethod':'claude.ai','apiProvider':'firstParty','analyticsDisabled':False,
           'projectsDirectory':'/example/projects','configDirectory':'/example/.claude','loginExpiresAt':None,
           'email':'person@example.com','orgId':'org-example','orgName':'Example','subscriptionType':'pro','storedClaudeAiLogin':True}
SIGNED_OUT={'loggedIn':False,'authMethod':'none','apiProvider':'firstParty','loginExpiresAt':None}

class SubscriptionTests(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('wb',ROOT/'skills/ai-workbench/scripts/workbench.py')
        self.w=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.w)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)

    def verify(self,reply,code=0):
        done=subprocess.CompletedProcess([],code,stdout=reply if isinstance(reply,str) else json.dumps(reply),stderr='')
        with patch.object(self.w,'resolve_command',side_effect=list),patch.object(self.w.subprocess,'run',return_value=done):
            self.w.verify_identity(PROFILE,{},Path(self.tmp.name))

    def refusal(self,reply,code=0):
        with self.assertRaises(self.w.SafeError) as error:self.verify(reply,code)
        return str(error.exception)

    def test_current_and_older_replies_are_accepted(self):
        self.verify(SIGNED_IN)
        self.verify({k:SIGNED_IN[k] for k in ('loggedIn','authMethod','apiProvider','email','orgId','orgName','subscriptionType')})
        self.verify({**SIGNED_IN,'email':'Person@Example.com','orgId':'ORG-EXAMPLE'})

    def test_signed_out_exit_code_gives_the_login_instruction(self):
        self.assertIn('claude auth login',self.refusal(SIGNED_OUT,code=1))

    def test_console_key_is_not_mistaken_for_a_subscription(self):
        # Claude Code 2.1.121 printed authMethod "claude.ai" for a Console key saved by /login.
        self.assertIn('API key',self.refusal({**SIGNED_IN,'apiKeySource':'/login managed key','subscriptionType':None}))

    def test_other_sign_in_methods_are_refused(self):
        for change in ({'authMethod':'oauth_token'},{'authMethod':'third_party'},{'apiProvider':'gateway'}):
            with self.subTest(change=change):self.assertIn('not with a Claude subscription',self.refusal({**SIGNED_IN,**change}))

    def test_mismatch_names_the_problem_but_not_the_account(self):
        email=self.refusal({**SIGNED_IN,'email':'other@example.net'})
        self.assertIn('different email',email);self.assertNotIn('other@example.net',email)
        org=self.refusal({**SIGNED_IN,'orgId':'org-private'})
        self.assertIn('different organisation',org);self.assertNotIn('org-private',org)

    def test_missing_or_unknown_details_stop(self):
        for change in ({'email':None},{'orgId':None}):
            with self.subTest(change=change):self.assertIn('does not report',self.refusal({**SIGNED_IN,**change}))
        for reply in ({},[],{'loggedIn':'yes'}):
            with self.subTest(reply=reply):self.assertIn('does not recognise',self.refusal(reply))
        self.refusal('not json',code=1)
        self.refusal(SIGNED_IN,code=2)

    def test_exit_one_is_still_a_failure_for_cloud_identity(self):
        with patch.object(self.w,'resolve_command',side_effect=list),patch.object(self.w.subprocess,'run',return_value=subprocess.CompletedProcess([],1,stdout='{}',stderr='')):
            with self.assertRaises(self.w.SafeError):self.w.run_json(['aws','sts','get-caller-identity'],{},Path(self.tmp.name))

if __name__=='__main__':unittest.main()
