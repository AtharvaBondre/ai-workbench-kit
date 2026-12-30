"""Windows behaviour: simulated on every system, and exercised for real on Windows.

Synthetic fixtures only. The real-Windows tests use throwaway batch files in a
temporary folder; they never touch an installed client, account or credential store.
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
SCRIPT=ROOT/'skills/ai-workbench/scripts/workbench.py'
ON_WINDOWS=os.name=='nt'

class Base(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('wb',SCRIPT)
        self.w=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.w)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.project=self.root/'original';self.project.mkdir()

    def api_config(self):
        config=self.root/'profiles.json'
        config.write_text(json.dumps({'version':1,'profiles':{'api':{'kind':'api','key_env':'FIXTURE_KEY','model':'example-model'}}}),encoding='utf-8')
        return config

    def launch_args(self,resume='existing-session'):
        return argparse.Namespace(config=str(self.api_config()),profile='api',project=str(self.project),resume=resume,execute=True,confirm_idle=True)

class SimulatedWindowsTests(Base):
    """Run on macOS and Linux too, by telling the helper it is on Windows."""
    def launch(self,found,resume='existing-session'):
        source={'HOME':str(self.root),'USERPROFILE':str(self.root),'FIXTURE_KEY':'fixture-not-a-real-key'}
        with patch.object(self.w,'IS_WINDOWS',True),patch.dict(os.environ,source,clear=True),patch.object(self.w,'settings_paths',return_value=[]),patch.object(self.w.shutil,'which',return_value=found),patch.object(self.w.subprocess,'call',return_value=0) as child,contextlib.redirect_stdout(io.StringIO()):
            try:self.w.launch(self.launch_args(resume))
            except SystemExit as ended:self.assertEqual(ended.code,0)
        return child

    def test_launch_runs_and_starts_the_file_found_on_path(self):
        child=self.launch('C:\\Tools\\claude.cmd')
        child.assert_called_once()
        self.assertEqual(child.call_args.args[0],['C:\\Tools\\claude.cmd','--model','example-model','--resume','existing-session'])
        self.assertEqual(child.call_args.kwargs['env']['ANTHROPIC_API_KEY'],'fixture-not-a-real-key')

    def test_batch_launcher_never_receives_special_characters(self):
        with self.assertRaises(self.w.SafeError):self.launch('C:\\Tools\\claude.cmd',resume='session & calc')
        with self.assertRaises(self.w.SafeError):self.launch('C:\\Tools\\CLAUDE.BAT',resume='%PATH%')

    def test_real_program_receives_values_unchanged(self):
        child=self.launch('C:\\Tools\\claude.exe',resume='my session')
        self.assertEqual(child.call_args.args[0][-1],'my session')

    def test_missing_program_is_named(self):
        with patch.object(self.w,'IS_WINDOWS',True),patch.object(self.w.shutil,'which',return_value=None):
            with self.assertRaises(self.w.SafeError) as error:self.w.resolve_command(['az','account','show'])
        self.assertIn('az',str(error.exception))

    def test_other_systems_keep_the_plain_command(self):
        with patch.object(self.w,'IS_WINDOWS',False),patch.object(self.w.shutil,'which') as which:
            self.assertEqual(self.w.resolve_command(['claude','--resume','my session']),['claude','--resume','my session'])
        which.assert_not_called()

    def test_identity_check_uses_the_resolved_launcher(self):
        done=subprocess.CompletedProcess([],0,stdout='{"id":"sub-example"}',stderr='')
        with patch.object(self.w,'IS_WINDOWS',True),patch.object(self.w.shutil,'which',return_value='C:\\Tools\\az.cmd'),patch.object(self.w.subprocess,'run',return_value=done) as run:
            self.assertEqual(self.w.run_json(['az','account','show','--output','json'],{},self.root),{'id':'sub-example'})
        self.assertEqual(run.call_args.args[0][0],'C:\\Tools\\az.cmd')

    def test_settings_are_looked_up_in_windows_locations(self):
        env={'USERPROFILE':str(self.root/'profile'),'HOME':str(self.root/'unix-home'),'PROGRAMFILES':str(self.root/'Program Files')}
        with patch.object(self.w,'IS_WINDOWS',True):paths=self.w.settings_paths(self.project,env)
        self.assertIn(self.root/'profile'/'.claude'/'settings.json',paths)
        self.assertIn(self.root/'Program Files'/'ClaudeCode'/'managed-settings.json',paths)
        shown=' '.join(map(str,paths))
        self.assertNotIn('unix-home',shown);self.assertNotIn('claude-code',shown);self.assertNotIn('Application Support',shown)

    def test_wizard_next_step_uses_windows_wording(self):
        output=self.root/'my folder'/'profiles.json';stream=io.StringIO()
        with patch.object(self.w,'IS_WINDOWS',True),patch('builtins.input',side_effect=['2','','1','EXAMPLE_API_KEY','','save']),contextlib.redirect_stdout(stream):
            self.w.configure(argparse.Namespace(output=str(output)))
        self.assertIn('py workbench.py check-config --config "'+str(output)+'"',stream.getvalue())
        self.assertNotIn('python3',stream.getvalue())

    def test_doctor_explains_windows_only_on_windows(self):
        home={'HOME':str(self.root),'USERPROFILE':str(self.root)}  # never read a contributor's own settings
        with patch.dict(os.environ,home):
            os.environ.pop('CLAUDE_CONFIG_DIR',None)
            self.assertEqual('windows' in self.w.doctor(),ON_WINDOWS)
            with patch.object(self.w,'IS_WINDOWS',True):report=self.w.doctor()
        self.assertIn('git_for_windows',report['windows']);self.assertTrue(report['windows']['notes'])

class EncodingTests(Base):
    """Windows editors and consoles do not default to UTF-8; the helper must not care."""
    def test_profile_saved_with_byte_order_mark_is_accepted(self):
        config=self.root/'bom.json'
        config.write_bytes(b'\xef\xbb\xbf'+json.dumps({'version':1,'profiles':{'api':{'kind':'api','key_env':'EXAMPLE_KEY'}}}).encode('utf-8'))
        self.assertTrue(self.w.check_config(config)['valid'])

    def test_usage_log_is_read_as_utf8(self):
        log=self.root/'claude.jsonl';model='mod\u00e8le-\u00fc'
        row={'timestamp':'2026-01-02T00:00:00Z','type':'assistant','message':{'id':'m','model':model,'usage':{'input_tokens':10,'output_tokens':2}}}
        log.write_bytes(json.dumps(row,ensure_ascii=False).encode('utf-8'))
        report=self.w.usage_report([log],'claude',self.w.parse_time('2026-01-01T00:00:00Z'))
        self.assertIn(model,report['model_tokens'])

    def test_written_files_use_the_same_bytes_everywhere(self):
        target=self.root/'out.json';self.w.private_json(target,{'ok':True})
        self.assertEqual(target.read_bytes(),b'{\n  "ok": true\n}\n')

@unittest.skipUnless(ON_WINDOWS,'Needs a real Windows command interpreter')
class RealWindowsTests(Base):
    def batch(self,name,lines):
        folder=self.root/'bin';folder.mkdir(exist_ok=True)
        (folder/name).write_bytes('\r\n'.join(['@echo off',*lines,'']).encode('ascii'))
        return folder

    def on_path(self,folder,**extra):
        return patch.dict(os.environ,{'PATH':str(folder)+os.pathsep+os.environ['PATH'],**extra})

    def test_batch_launcher_really_starts_with_a_child_only_key(self):
        folder=self.batch('claude.cmd',['>"%~dp0args.txt" echo %*','>"%~dp0key.txt" echo %ANTHROPIC_API_KEY%','exit 7'])
        with self.on_path(folder,FIXTURE_KEY='fixture-not-a-real-key'),patch.object(self.w,'settings_paths',return_value=[]),contextlib.redirect_stdout(io.StringIO()):
            os.environ.pop('ANTHROPIC_API_KEY',None)
            with self.assertRaises(SystemExit) as ended:self.w.launch(self.launch_args())
            self.assertNotIn('ANTHROPIC_API_KEY',os.environ)
        self.assertEqual(ended.exception.code,7)
        self.assertEqual((folder/'args.txt').read_text().strip(),'--model example-model --resume existing-session')
        self.assertEqual((folder/'key.txt').read_text().strip(),'fixture-not-a-real-key')

    def test_batch_identity_command_really_returns_json(self):
        folder=self.batch('az.cmd',['echo {"id":"sub-example","tenantId":"tenant-example"}'])
        with self.on_path(folder):
            result=self.w.run_json(['az','account','show','--output','json'],dict(os.environ),self.root)
        self.assertEqual(result,{'id':'sub-example','tenantId':'tenant-example'})

    def test_directory_junction_is_never_followed(self):
        outside=self.root/'outside';outside.mkdir();(outside/'elsewhere.txt').write_text('x')
        inside=self.root/'inside';inside.mkdir();(inside/'kept.txt').write_text('y')
        jump=inside/'jump'
        made=subprocess.run(['cmd','/c','mklink','/J',str(jump),str(outside)],capture_output=True)
        if made.returncode:self.skipTest('Could not create a directory junction here.')
        self.assertTrue((jump/'elsewhere.txt').is_file(),'The junction itself must work for this test to mean anything')
        self.assertTrue(self.w.is_link(jump))
        self.assertEqual([Path(r['path']).name for r in self.w.snapshot([inside])['files']],['kept.txt'])
        with self.assertRaises(self.w.SafeError):self.w.snapshot([jump])

    def test_home_folder_comes_from_userprofile(self):
        self.assertEqual(self.w.home_dir({'USERPROFILE':'C:\\Users\\example','HOME':'/c/Users/other'}),Path('C:\\Users\\example'))

if __name__=='__main__':unittest.main()
