"""Ordinary existing setups must launch; anything that changes the route must still stop.

Made-up settings in temporary folders only. No client, account or real store is read.
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
BEDROCK={'kind':'bedrock','aws_profile':'coding','region':'us-west-2','account_id':'123456789012','principal_arn':'arn:aws:iam::123456789012:user/coding'}
FOUNDRY={'kind':'foundry','resource':'example-resource','subscription_id':'sub','tenant_id':'tenant','azure_account':'person@example.com','key_env':'FIXTURE_KEY'}
API={'kind':'api','key_env':'FIXTURE_KEY'}
WORK={'kind':'subscription','email':'person@example.com','organization_id':'org-example'}
# The shape the client's own Bedrock wizard saves, with invented values.
WIZARD={'CLAUDE_CODE_USE_BEDROCK':'1','AWS_PROFILE':'coding','AWS_REGION':'us-west-2','ANTHROPIC_DEFAULT_OPUS_MODEL':'private-opus-id'}

class Base(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('wb',ROOT/'skills/ai-workbench/scripts/workbench.py')
        self.w=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.w)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.home=self.root/'home';self.project=self.home/'code'/'project';self.project.mkdir(parents=True)
        self.env={'HOME':str(self.home),'USERPROFILE':str(self.home)}

    def save(self,data,folder='.claude',name='settings.json'):
        target=self.home/folder/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(data),encoding='utf-8');return target

    def review(self,settings,profile):
        path=self.save(settings);env=self.w.child_environment(self.env,profile)
        conflicts,notes=self.w.review_settings([path],profile,env)
        shown=json.dumps([conflicts,notes])
        return [c['key'] for c in conflicts],{n['key']:n['note'] for n in notes},shown

class SettingsReviewTests(Base):
    def test_saved_model_is_a_note_not_a_refusal(self):
        for profile in (WORK,API,BEDROCK,FOUNDRY):
            with self.subTest(kind=profile['kind']):
                conflicts,notes,_=self.review({'model':'opus'},profile)
                self.assertEqual(conflicts,[]);self.assertIn('will be used',notes['model'])
                self.assertIn('not used',self.review({'model':'opus'},{**profile,'model':'example-model'})[1]['model'])

    def test_wizard_settings_for_the_same_account_are_accepted(self):
        conflicts,notes,shown=self.review({'env':WIZARD},BEDROCK)
        self.assertEqual(conflicts,[]);self.assertEqual(notes['env.AWS_PROFILE'],'same as this profile')
        self.assertIn('chooses a model',notes['env.ANTHROPIC_DEFAULT_OPUS_MODEL'])
        self.assertNotIn('private-opus-id',shown)

    def test_any_different_account_detail_still_stops(self):
        for key,value in (('AWS_PROFILE','hush-other'),('AWS_REGION','eu-hush-1'),('AWS_REGION',''),('CLAUDE_CODE_USE_BEDROCK','0'),
                          ('CLAUDE_CODE_USE_VERTEX','1'),('ANTHROPIC_BASE_URL','https://hush.invalid'),('AWS_BEARER_TOKEN_BEDROCK','hush-token'),
                          ('ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION','eu-hush-1')):
            with self.subTest(key=key,value=value):
                conflicts,_,shown=self.review({'env':{**WIZARD,key:value}},BEDROCK)
                self.assertEqual(conflicts,['env.'+key]);self.assertNotIn('hush',shown)

    def test_wizard_settings_stop_every_other_route(self):
        for profile in (WORK,API,FOUNDRY):
            with self.subTest(kind=profile['kind']):self.assertEqual(self.review({'env':WIZARD},profile)[0],['env.CLAUDE_CODE_USE_BEDROCK'])

    def test_a_settings_pin_may_not_replace_a_profile_pin(self):
        self.assertEqual(self.review({'env':WIZARD},{**BEDROCK,'opus_model':'example-other'})[0],['env.ANTHROPIC_DEFAULT_OPUS_MODEL'])
        self.assertEqual(self.review({'env':WIZARD},{**BEDROCK,'opus_model':'private-opus-id'})[0],[])

    def test_blank_value_is_harmless_unless_it_erases_the_key(self):
        self.assertEqual(self.review({'env':{'CLAUDE_CODE_USE_VERTEX':'','ANTHROPIC_BASE_URL':''}},API)[0],[])
        self.assertEqual(self.review({'env':{'ANTHROPIC_API_KEY':''}},API)[0],['env.ANTHROPIC_API_KEY'])
        self.assertEqual(self.review({'env':{'ANTHROPIC_FOUNDRY_API_KEY':''}},FOUNDRY)[0],['env.ANTHROPIC_FOUNDRY_API_KEY'])

    def test_saved_keys_and_helpers_stop(self):
        for settings in ({'apiKeyHelper':'x'},{'awsCredentialExport':'x'},{'env':{'ANTHROPIC_API_KEY':'x'}},{'env':{'ANTHROPIC_AUTH_TOKEN':'x'}}):
            with self.subTest(settings=settings):
                for profile in (WORK,API,BEDROCK):self.assertEqual(len(self.review(settings,profile)[0]),1)

    def test_company_login_rule_must_match_the_profile(self):
        self.assertEqual(self.review({'forceLoginMethod':'claudeai','forceLoginOrgUUID':['org-other','ORG-example']},WORK)[0],[])
        self.assertEqual(self.review({'forceLoginMethod':'console','forceLoginOrgUUID':'org-other'},WORK)[0],['forceLoginMethod','forceLoginOrgUUID'])
        self.assertEqual(self.review({'forceLoginMethod':'claudeai'},API)[0],['forceLoginMethod'])

    def test_only_the_same_profile_may_be_refreshed(self):
        for command in ('aws sso login','aws sso login --profile coding','aws sso login --profile=coding'):
            with self.subTest(command=command):self.assertEqual(self.review({'awsAuthRefresh':command},BEDROCK)[0],[])
        for command in ('aws sso login --profile other','aws sso login --profile coding; other','aws sso login --profile "coding',['aws'],None):
            with self.subTest(command=command):self.assertEqual(self.review({'awsAuthRefresh':command},BEDROCK)[0],['awsAuthRefresh'])

    def test_unrelated_preferences_do_not_stop(self):
        self.assertEqual(self.review({'env':{'CLAUDE_CODE_USE_POWERSHELL_TOOL':'1','AWS_PROFILE':'tools'}},WORK)[0],[])
        self.assertEqual(self.w.child_environment({'CLAUDE_CODE_USE_POWERSHELL_TOOL':'1'},WORK),{'CLAUDE_CODE_USE_POWERSHELL_TOOL':'1'})

    def test_model_address_in_another_account_or_region_stops(self):
        here='arn:aws:bedrock:us-west-2:123456789012:application-inference-profile/x'
        for bad in (here.replace('us-west-2','eu-central-1'),here.replace('123456789012','999999999999')):
            for settings in ({'model':bad},{'modelOverrides':{'example':bad}},{'env':{'ANTHROPIC_MODEL':bad}},{'env':{'ANTHROPIC_DEFAULT_OPUS_MODEL':bad}}):
                with self.subTest(settings=settings):
                    conflicts,_,shown=self.review(settings,BEDROCK);self.assertEqual(len(conflicts),1);self.assertNotIn('arn:',shown)
        for good in (here,'arn:aws:bedrock:us-west-2::foundation-model/x','us.example-model'):
            with self.subTest(good=good):self.assertEqual(self.review({'model':good,'modelOverrides':{'example':good},'env':{'ANTHROPIC_MODEL':good}},BEDROCK)[0],[])

    def test_company_gateway_and_policy_program_stop(self):
        self.assertEqual(self.review({'forceLoginGatewayUrl':'https://hush.invalid','policyHelper':{'path':'/x'}},API)[0],['forceLoginGatewayUrl','policyHelper'])

    def test_price_and_tool_preferences_do_not_stop(self):
        extra={'DISABLE_PROMPT_CACHING':'1','DISABLE_PROMPT_CACHING_OPUS':'1','ANTHROPIC_BETAS':'x','ANTHROPIC_CUSTOM_MODEL_OPTION':'x','ANTHROPIC_BEDROCK_SERVICE_TIER':'flex','AWS_PAGER':'cat','AWS_SDK_LOAD_CONFIG':'1','ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION':'us-west-2'}
        self.assertEqual(self.review({'env':extra},BEDROCK)[0],[])

    def test_worktree_reads_the_main_checkout_local_settings(self):
        main=self.home/'main';private=main/'.git'/'worktrees'/'side';private.mkdir(parents=True);(private/'commondir').write_text('../..\n')
        side=self.home/'side';(side/'inner').mkdir(parents=True);(side/'.git').write_text('gitdir: '+str(private)+'\n')
        for start in (side,side/'inner'):self.assertIn(main/'.claude'/'settings.local.json',self.w.settings_paths(start,self.env))
        self.assertIsNone(self.w.main_checkout(main));self.assertIsNone(self.w.main_checkout(self.project))
        (side/'.git').write_text('gitdir: missing\n');self.assertIsNone(self.w.main_checkout(side))

    def test_split_managed_policy_is_read(self):
        store=self.home/'.claude';self.save({},'.claude','managed-settings.json')
        piece=self.save({'apiKeyHelper':'x'},'.claude/managed-settings.d','10-login.json');hidden=self.save({},'.claude/managed-settings.d','.draft.json')
        paths=self.w.settings_paths(self.project,self.env)
        self.assertIn(piece,paths);self.assertNotIn(hidden,paths);self.assertIn(store/'settings.json',paths)

class ModelPinTests(Base):
    def test_pins_reach_only_the_child(self):
        for profile in (BEDROCK,FOUNDRY):
            p=self.w.validate_profile({**profile,'opus_model':'example-opus','haiku_model':'example-haiku'})
            env=self.w.child_environment({**self.env,'ANTHROPIC_DEFAULT_SONNET_MODEL':'inherited'},p)
            self.assertEqual((env['ANTHROPIC_DEFAULT_OPUS_MODEL'],env['ANTHROPIC_DEFAULT_HAIKU_MODEL']),('example-opus','example-haiku'))
            self.assertNotIn('ANTHROPIC_DEFAULT_SONNET_MODEL',env)

    def test_pins_are_checked_and_cloud_only(self):
        for bad in ({**BEDROCK,'opus_model':'--flag'},{**WORK,'opus_model':'example'},{**API,'haiku_model':'example'}):
            with self.subTest(bad=bad),self.assertRaises(self.w.SafeError):self.w.validate_profile(bad)

class SeparateFolderTests(Base):
    def setUp(self):
        super().setUp();self.real_paths=self.w.settings_paths
        self.profile={**WORK,'config_dir':'~/.claude-work'};self.folder=self.home/'.claude-work'

    def scan(self,project,env):
        # A real company policy on the computer running the tests must not affect them.
        return [p for p in self.real_paths(project,env) if self.root in p.parents]

    def launch(self,profile,execute=False,reply=None,extra=None,code=0):
        config=self.root/'profiles.json';config.write_text(json.dumps({'version':1,'profiles':{'work':profile}}),encoding='utf-8')
        args=argparse.Namespace(config=str(config),profile='work',project=str(self.project),resume=None,execute=execute,confirm_idle=True,reviewed_provider_policy=True)
        done=subprocess.CompletedProcess([],code,stdout=json.dumps(reply),stderr='');output=io.StringIO()
        with patch.dict(os.environ,{**self.env,**(extra or {})},clear=True),patch.object(self.w,'settings_paths',side_effect=self.scan),patch.object(self.w,'resolve_command',side_effect=list),patch.object(self.w.shutil,'which',return_value='/fake/claude'),patch.object(self.w.subprocess,'run',return_value=done) as status,patch.object(self.w.subprocess,'call',return_value=0) as child,contextlib.redirect_stdout(output):
            try:self.w.launch(args)
            except SystemExit as ended:self.assertEqual(ended.code,0)
        return json.loads(output.getvalue().split('Launching terminal')[0]),status,child

    def reply(self,**change):
        return {'loggedIn':True,'authMethod':'claude.ai','email':'person@example.com','orgId':'org-example','configDirectory':str(self.folder),**change}

    def test_folder_is_used_for_both_the_check_and_the_session(self):
        self.folder.mkdir()
        plan,status,child=self.launch(self.profile,True,self.reply(),extra={'CLAUDE_CONFIG_DIR':str(self.root/'inherited')})
        self.assertEqual(status.call_args.kwargs['env']['CLAUDE_CONFIG_DIR'],str(self.folder))
        self.assertEqual(child.call_args.kwargs['env']['CLAUDE_CONFIG_DIR'],str(self.folder))
        self.assertEqual(plan['claude_folder'],str(self.folder));self.assertIn('separate folder',plan['history'])

    def test_other_account_settings_in_the_normal_folder_do_not_apply(self):
        self.save({'env':WIZARD})
        self.assertEqual(self.launch(self.profile)[0]['conflicts'],[])
        with self.assertRaises(self.w.SafeError):self.launch(WORK)
        self.save({'env':WIZARD},'.claude-work')
        with self.assertRaises(self.w.SafeError):self.launch(self.profile)

    def test_missing_folder_or_wrong_account_never_starts(self):
        self.assertEqual([n['profile_field'] for n in self.launch(self.profile)[0]['notes']],['config_dir'])
        with self.assertRaises(self.w.SafeError) as error:self.launch(self.profile,True,self.reply())
        self.assertIn('does not exist',str(error.exception))
        self.folder.mkdir()
        with self.assertRaises(self.w.SafeError) as error:self.launch(self.profile,True,{'loggedIn':False},code=1)
        self.assertIn('CLAUDE_CONFIG_DIR',str(error.exception))
        with self.assertRaises(self.w.SafeError):self.launch(self.profile,True,self.reply(email='other@example.net'))
        with self.assertRaises(self.w.SafeError) as error:self.launch(self.profile,True,self.reply(configDirectory=str(self.home/'.claude')))
        self.assertIn('not using the folder',str(error.exception))

    def test_older_client_without_the_folder_field_is_accepted(self):
        self.folder.mkdir();reply=self.reply();del reply['configDirectory']
        self.launch(self.profile,True,reply)[2].assert_called_once()

    def test_folder_must_be_full_and_not_the_normal_one(self):
        with patch.dict(os.environ,self.env):
            for value in ('relative','~','~other/x','~/.claude','~/.claude/',str(self.home/'.claude'),'$HOME/x'):
                with self.subTest(value=value),self.assertRaises(self.w.SafeError):self.w.validate_profile({**WORK,'config_dir':value})
            self.w.validate_profile({**WORK,'config_dir':str(self.folder)})

    def test_settings_may_not_point_elsewhere(self):
        self.assertEqual(self.review({'env':{'CLAUDE_CONFIG_DIR':str(self.folder)}},self.profile)[0],[])
        self.assertEqual(self.review({'env':{'CLAUDE_CONFIG_DIR':str(self.folder)}},WORK)[0],['env.CLAUDE_CONFIG_DIR'])
        for value in (str(self.home/'.claude'),'.claude'):self.assertEqual(self.review({'env':{'CLAUDE_CONFIG_DIR':value}},WORK)[0],['env.CLAUDE_CONFIG_DIR'])

    def test_a_link_to_the_normal_folder_is_not_a_separate_folder(self):
        (self.home/'.claude').mkdir()
        try:(self.home/'.claude-link').symlink_to(self.home/'.claude',target_is_directory=True)
        except OSError:self.skipTest('This user may not create symbolic links (on Windows, turn on Developer Mode).')
        with patch.dict(os.environ,self.env),self.assertRaises(self.w.SafeError):self.w.validate_profile({**WORK,'config_dir':'~/.claude-link'})

    def test_folder_set_in_the_terminal_is_mentioned(self):
        plan,_,_=self.launch(API,extra={'CLAUDE_CONFIG_DIR':str(self.folder)})
        self.assertEqual([n['shell_variable'] for n in plan['notes']],['CLAUDE_CONFIG_DIR'])

    def test_unexpanded_home_shorthand_is_refused(self):
        with self.assertRaises(self.w.SafeError):self.w.settings_paths(self.project,{**self.env,'CLAUDE_CONFIG_DIR':'~/.claude-work'})

    def test_dropped_shell_pin_is_mentioned(self):
        plan,_,_=self.launch(BEDROCK,extra={'ANTHROPIC_DEFAULT_OPUS_MODEL':'private-opus-id'})
        self.assertEqual([n['shell_variable'] for n in plan['notes']],['ANTHROPIC_DEFAULT_OPUS_MODEL']);self.assertNotIn('private-opus-id',json.dumps(plan))

class HomeFolderTests(Base):
    def test_missing_home_folder_is_explained(self):
        with patch.object(self.w.Path,'home',side_effect=RuntimeError),self.assertRaises(self.w.SafeError):self.w.home_dir({})

class NewUserTests(Base):
    def test_organisation_name_is_questioned_but_a_real_id_is_not(self):
        config=self.root/'p.json'
        for value,warned in (('Personal',True),('00000000-0000-4000-8000-000000000000',False)):
            config.write_text(json.dumps({'version':1,'profiles':{'work':{**WORK,'organization_id':value}}}))
            report=self.w.check_config(config);self.assertTrue(report['valid']);self.assertEqual('warning' in report['profiles'][0],warned)

    def test_wrong_file_and_profile_names_are_explained(self):
        with self.assertRaises(self.w.SafeError) as error:self.w.read_json(self.root/'absent.json')
        self.assertIn('absent.json',str(error.exception))
        config=self.root/'p.json';config.write_text(json.dumps({'version':1,'profiles':{'work':WORK}}))
        with self.assertRaises(self.w.SafeError) as error:self.w.launch(argparse.Namespace(config=str(config),profile='wrok'))
        self.assertIn('work',str(error.exception))

class RetentionTests(Base):
    def retention(self,**extra):return self.w.transcript_retention({**self.env,**extra})

    def test_default_and_saved_periods(self):
        self.assertEqual((self.retention()['days'],self.retention()['source']),(30,'client default'))
        self.save({'cleanupPeriodDays':3650});self.assertEqual(self.retention()['days'],3650)
        self.save({'cleanupPeriodDays':90},'.claude-work');self.assertEqual(self.retention(CLAUDE_CONFIG_DIR=str(self.home/'.claude-work'))['days'],90)

    def test_unusable_values_are_reported_not_guessed(self):
        for value in (0,-1,True,'90',1.5):
            with self.subTest(value=value):self.save({'cleanupPeriodDays':value});self.assertIsNone(self.retention()['days'])
        self.save({}).write_text('{broken');self.assertIsNone(self.retention()['days'])

if __name__=='__main__':unittest.main()
