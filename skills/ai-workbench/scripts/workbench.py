#!/usr/bin/env python3
"""AI Workbench Kit: local, dependency-free setup and continuity helpers.

No network calls except identity checks and the interactive Claude child on an
explicit `launch --execute`. No transcript, credential or app-store writes.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import getpass
import warnings
import json
import os
from pathlib import Path
import re
import shutil
import shlex
import subprocess
import sys

VERSION = '0.5.0'
SKILL = Path(__file__).resolve().parents[1]
IS_WINDOWS = os.name == 'nt'
class SafeError(Exception): pass

def is_link(path):
    """Symbolic link or Windows directory junction; neither is ever followed."""
    if os.path.islink(path): return True
    try: info = os.lstat(path)
    except OSError: return False
    return getattr(info, 'st_reparse_tag', 0) == 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT

def home_dir(env):
    """Where the Claude client keeps its store: %USERPROFILE% on Windows, $HOME elsewhere."""
    try: return Path(env.get('USERPROFILE' if IS_WINDOWS else 'HOME') or Path.home())
    except RuntimeError: raise SafeError('Cannot find your home folder: '+('USERPROFILE' if IS_WINDOWS else 'HOME')+' is not set in this terminal.')

def parse_time(value):
    try:
        d = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d
    except (ValueError, AttributeError): return None

def private_json(path, value):
    """Exclusive file creation; never overwrite or follow a destination link.

    The owner-only mode applies on macOS/Linux. Windows ignores it: there the
    file takes the permissions of its folder, so keep it under the user profile.
    """
    path = Path(path).expanduser().absolute()
    if not path.parent.is_dir(): raise SafeError('Output parent must already exist; choose a private local folder.')
    if is_link(path): raise SafeError('Output already exists; choose a new filename.')
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f: json.dump(value, f, indent=2); f.write('\n')
    except FileExistsError: raise SafeError('Output already exists; choose a new filename.')

def read_json(path):
    try:
        # utf-8-sig also accepts the byte-order mark that Windows editors add.
        with open(Path(path).expanduser(), encoding='utf-8-sig') as f: return json.load(f)
    except FileNotFoundError: raise SafeError('File not found: '+Path(path).name+'. Check the path you gave.')
    except (ValueError, OSError): raise SafeError('Cannot read '+Path(path).name+' as a JSON file; check its path and syntax, and that it is saved as UTF-8.')

COMMON = {'kind','model','config_dir'}
# Cloud routes only: the exact model each short name (opus, sonnet...) means in that account.
PINS = {'opus_model':'ANTHROPIC_DEFAULT_OPUS_MODEL','sonnet_model':'ANTHROPIC_DEFAULT_SONNET_MODEL',
        'haiku_model':'ANTHROPIC_DEFAULT_HAIKU_MODEL','fable_model':'ANTHROPIC_DEFAULT_FABLE_MODEL'}
FIELDS = {
    'subscription': {'email','organization_id'},
    'api': {'key_env','keychain_service','keychain_account'},
    'bedrock': {'aws_profile','region','account_id','principal_arn',*PINS},
    'foundry': {'resource','subscription_id','tenant_id','azure_account','key_env','keychain_service','keychain_account',*PINS},
}
REQUIRED = {
    'subscription': {'email','organization_id'},
    'api': set(),
    'bedrock': {'aws_profile','region','account_id','principal_arn'},
    'foundry': {'resource','subscription_id','tenant_id','azure_account'},
}

def looks_like_secret(value):
    return bool(re.search(r'\b(?:sk-ant-|github_pat_|ghp_)[A-Za-z0-9_-]{15,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|-----BEGIN .*PRIVATE KEY-----',value))

def config_folder(p,env):
    """The profile's own Claude folder as an absolute path, or None for the normal one."""
    value=p.get('config_dir')
    if value is None: return None
    home=home_dir(env)
    folder=home/value[2:] if re.match(r'~[/\\].',value) else Path(value)
    if not folder.is_absolute(): raise SafeError('config_dir must be a full path, or start with ~/ for your home folder.')
    if same_folder(folder,home/'.claude'):  # also catches a link or different letter case
        raise SafeError('config_dir names the normal Claude folder. Leave config_dir out, and use a terminal where CLAUDE_CONFIG_DIR is not set; naming the normal folder can make the CLI look for a different saved login.')
    return folder

def validate_profile(p):
    if not isinstance(p,dict) or not isinstance(p.get('kind'),str) or p.get('kind') not in FIELDS: raise SafeError('Unknown access kind.')
    kind=p['kind']
    if set(p)-(COMMON|FIELDS[kind]): raise SafeError('Unsupported profile fields. Store credential references, never literal secrets.')
    missing=sorted(name for name in REQUIRED[kind] if not isinstance(p.get(name),str) or not p[name].strip())
    if missing: raise SafeError('Missing required fields: '+', '.join(missing)+'. See the configuration reference for where to find them.')
    for field,value in p.items():
        if not isinstance(value,str) or '\x00' in value or '\n' in value: raise SafeError('Field '+field+' must be a single-line string.')
        if looks_like_secret(value): raise SafeError('A value looks like a credential. Enter only a credential reference, never the secret itself.')
        if value.startswith('REPLACE_') or '<' in value: raise SafeError('Replace the example placeholder in field '+field+'. See the configuration reference.')
    for field in ('model',*PINS):
        if field in p and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/\[\]-]*',p[field]): raise SafeError(('Model' if field=='model' else field)+' must be an identifier, not an option or command.')
    config_folder(p,os.environ)
    if kind in ('api','foundry'):
        by_env='key_env' in p
        by_keychain='keychain_service' in p and 'keychain_account' in p
        if by_keychain and (not p['keychain_service'].strip() or not p['keychain_account'].strip()):raise SafeError('keychain_service and keychain_account must both be nonempty labels.')
        if by_env == by_keychain: raise SafeError('Choose exactly one key reference: key_env OR keychain_service plus keychain_account.')
        if by_env and not re.fullmatch(r'[A-Z_][A-Z0-9_]*',p['key_env']): raise SafeError('Invalid environment variable name.')
        if not by_keychain and ({'keychain_service','keychain_account'} & set(p)): raise SafeError('Incomplete Keychain reference.')
    if kind=='bedrock':
        if not re.fullmatch(r'\d{12}',p['account_id']): raise SafeError('AWS account_id must contain 12 digits.')
        if f":{p['account_id']}:" not in p['principal_arn']: raise SafeError('Principal ARN does not belong to expected AWS account.')
    if kind=='foundry' and not re.fullmatch(r'[a-zA-Z0-9-]+',p['resource']): raise SafeError('Foundry resource must be a resource name, not a URL.')
    return p

def organization_warning(p):
    """An organisation ID is normally a UUID; a name such as "Personal" passes the format but fails at launch."""
    if p.get('kind')=='subscription' and not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',p['organization_id']):
        return 'organization_id does not look like an ID. Use the orgId value from "claude auth status --json", not the organisation name.'
    return None

def check_config(path):
    """Validate structure only; no secret lookup, app launch or provider call."""
    result={'valid':False,'profiles':[],'errors':[],'authentication':'not checked',
            'notice':'Offline structure check only. Account access, settings conflicts and model availability are separate checks.'}
    try:
        data=read_json(path)
        if not isinstance(data,dict) or set(data)!={'version','profiles'} or data.get('version')!=1 or not isinstance(data.get('profiles'),dict) or not data['profiles']:
            raise SafeError('Use version 1 and a nonempty profiles object; no other top-level fields are supported.')
        for name,profile in data['profiles'].items():
            if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,47}',name) or looks_like_secret(name):
                result['errors'].append('Profile names must be short lowercase labels using letters, numbers and hyphens.');continue
            try:
                validate_profile(profile)
                warning=organization_warning(profile)
                result['profiles'].append({'name':name,'kind':profile['kind'],'structure':'valid',**({'warning':warning} if warning else {})})
            except SafeError as error:
                result['profiles'].append({'name':name,'structure':'invalid','error':str(error)})
                result['errors'].append('Invalid profile: '+name)
        result['valid']=not result['errors']
    except SafeError as error:result['errors'].append(str(error))
    return result


def configure(args):
    """Create a single intent profile through nonsecret, explained questions."""
    output=Path(args.output).expanduser().absolute()
    if output.exists() or is_link(output):raise SafeError('Profile file already exists. Keep it; choose --output with a new filename. No overwrite or automatic merge.')
    print('Guided terminal profile setup — no AI, login, provider call or app change.')
    print('Desktop-only users: use the Desktop guide; this profile will NOT switch Desktop.')
    print('Enter labels and account identifiers only. Never paste an API key, password or token.')
    print('Help: references/configuration.md in the ai-workbench skill package. Ctrl+C cancels.')
    def ask(label,default=None,required=True):
        suffix=' ['+default+']' if default is not None else ''
        while True:
            try:value=input(label+suffix+': ').strip()
            except (EOFError,KeyboardInterrupt):raise SafeError('Setup cancelled; no profile was saved.')
            value=value or (default if default is not None else '')
            if looks_like_secret(value):raise SafeError('Credential-like input rejected. Use a reference name, not a secret. Nothing saved.')
            if value or not required:return value
            print('This field is required. See the configuration guide rather than guessing.')
    def choice(label,options,default=None):
        while True:
            value=ask(label,default)
            if value in options:return value
            print('Choose one of: '+', '.join(options)+'.')
    selected=choice('Access: 1 Subscription account, 2 Anthropic API, 3 AWS Bedrock, 4 Azure Foundry',{'1','2','3','4'})
    kind={'1':'subscription','2':'api','3':'bedrock','4':'foundry'}[selected]
    name=ask('Your short profile label (not an account, key, or model)',kind)
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,47}',name):raise SafeError('Use a lowercase label with letters, numbers and hyphens, up to 48 characters.')
    p={'kind':kind}
    questions={
      'subscription': [('email','Signed-in email — from the intended Claude account'),('organization_id','Organisation ID — the orgId value shown by: claude auth status (not the display name)')],
      'bedrock': [('aws_profile','Named AWS CLI profile — from your approved profile configuration'),('region','Approved runtime region — from the model deployment/account owner'),('account_id','Expected 12-digit AWS account ID — from your account guardrails'),('principal_arn','Expected exact principal ARN — from approved identity/guardrails')],
      'foundry': [('resource','Foundry resource name — from resource Overview; not a URL'),('subscription_id','Azure subscription ID — from the approved resource/account'),('tenant_id','Azure tenant ID — from the approved directory/account'),('azure_account','Expected Azure CLI user/account name — from approved account details')],
      'api': [],
    }
    for field,label in questions[kind]:p[field]=ask(label)
    if kind in ('api','foundry'):
        options={'1','2'} if sys.platform=='darwin' else {'1'}
        method=choice('Credential reference: 1 Environment variable NAME'+(', 2 Existing macOS Keychain entry' if '2' in options else ''),options,'1')
        if method=='1':p['key_env']=ask('Environment variable NAME (load it privately, or use --ask-key at launch without setting it)')
        else:
            p['keychain_service']=ask('Existing Keychain generic-password service/name')
            p['keychain_account']=ask('Existing Keychain generic-password account label')
    model=ask('Optional verified model/deployment ID; Enter keeps the client/provider default (not necessarily cheapest)',required=False)
    if model:p['model']=model
    if kind in ('bedrock','foundry'):
        print('Short names such as opus or haiku can point to a model your account does not have. Pinning sets the exact one.')
        print('Small background tasks may use your main model unless haiku is pinned, which can cost more.')
        if choice('Pin models for the short names: 1 No, 2 Yes',{'1','2'},'1')=='2':
            for field in PINS:
                pinned=ask('Exact model/deployment ID for '+field.removesuffix('_model')+'; Enter to skip',required=False)
                if pinned:p[field]=pinned
    if kind=='subscription':
        print('Two accounts signed in at once need one Claude folder each. A separate folder has its own history, settings and login.')
        folder=ask('Separate folder for this account, such as ~/.claude-work; Enter keeps the normal folder',required=False)
        if folder:p['config_dir']=folder
    validate_profile(p)
    payload={'version':1,'profiles':{name:p}}
    if organization_warning(p):print('Check this: '+organization_warning(p))
    print('Review this private configuration (references only):')
    print(json.dumps(payload,indent=2));print('New file: '+str(output))
    if ask('Type save to create this file, or cancel to stop','cancel').lower()!='save':
        print('Nothing saved. No folders or settings changed.');return
    output.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    private_json(output,payload)
    print('Saved a private profile file. Desktop and existing sessions are unchanged.')
    shown=subprocess.list2cmdline([str(output)]) if IS_WINDOWS else shlex.quote(str(output))
    print('Next: '+('py' if IS_WINDOWS else 'python3')+' workbench.py check-config --config '+shown)
    print('Then preview launch using this profile label, the same config path, and your original project folder.')


def routing_key(key):
    if key=='CLAUDE_CODE_USE_POWERSHELL_TOOL': return False  # a shell-tool preference, not a provider switch
    return key.startswith(('ANTHROPIC_', 'CLAUDE_CODE_USE_', 'CLAUDE_CODE_OAUTH_', 'AWS_', 'AZURE_')) or key in {'CLAUDE_CODE_API_KEY','CLAUDE_CODE_SKIP_BEDROCK_AUTH','CLAUDE_CODE_SKIP_FOUNDRY_AUTH','CLAUDE_CODE_SKIP_VERTEX_AUTH','DISABLE_PROMPT_CACHING'} or key.startswith('DISABLE_PROMPT_CACHING_')

def child_environment(source,p):
    # Store locations survive; switching them would make existing sessions disappear.
    keep={'AWS_CONFIG_FILE','AWS_SHARED_CREDENTIALS_FILE','AZURE_CONFIG_DIR'} if p['kind'] in ('bedrock','foundry') else set()
    env={k:v for k,v in source.items() if not routing_key(k) or k in keep}
    if p['kind']=='bedrock': env.update(CLAUDE_CODE_USE_BEDROCK='1',AWS_PROFILE=p['aws_profile'],AWS_REGION=p['region'],AWS_DEFAULT_REGION=p['region'])
    if p['kind']=='foundry': env.update(CLAUDE_CODE_USE_FOUNDRY='1',ANTHROPIC_FOUNDRY_RESOURCE=p['resource'])
    env.update({name:p[field] for field,name in PINS.items() if field in p})
    folder=config_folder(p,source)
    if folder: env['CLAUDE_CONFIG_DIR']=str(folder)
    return env

def main_checkout(project):
    """For a git worktree, the main checkout: the client reads its local settings from there."""
    for folder in [project,*project.parents]:
        marker=folder/'.git'
        if marker.is_dir(): return None
        if not marker.is_file(): continue
        try:
            text=marker.read_text(encoding='utf-8').strip()
            if not text.startswith('gitdir:'): return None
            private=(folder/text[7:].strip()).resolve()
            common=(private/(private/'commondir').read_text(encoding='utf-8').strip()).resolve()
        except (OSError,ValueError): return None  # a submodule, or not readable: nothing more to scan
        return common.parent if common.name=='.git' else None
    return None

def settings_paths(project,env):
    # The client does not expand "~" here, so neither does this check.
    store=Path(env.get('CLAUDE_CONFIG_DIR',str(home_dir(env)/'.claude')))
    if not store.is_absolute(): raise SafeError('CLAUDE_CONFIG_DIR must be absolute so settings and sessions resolve consistently.')
    paths=[store/'settings.json', store/'settings.local.json', store/'managed-settings.json']
    home=home_dir(env).resolve()
    main=main_checkout(project)
    if main: paths.append(main/'.claude/settings.local.json')
    for folder in [project,*project.parents]:
        # With another store selected, ~/.claude holds a different account's user settings, which the client does not read.
        if folder!=project and same_folder(folder,home): continue
        paths.extend([folder/'.claude/settings.json',folder/'.claude/settings.local.json'])
    if IS_WINDOWS:
        # Documented as C:\Program Files\ClaudeCode; the older ProgramData location is no longer read by the client.
        paths.extend(Path(base)/'ClaudeCode'/'managed-settings.json' for base in (env.get('PROGRAMFILES'),'C:\\Program Files') if base)
    elif sys.platform=='darwin': paths.append(Path('/Library/Application Support/ClaudeCode/managed-settings.json'))
    else: paths.append(Path('/etc/claude-code/managed-settings.json'))
    # Administrators can split a policy into pieces; the client ignores hidden files there.
    for policy in [p for p in paths if p.name=='managed-settings.json']:
        paths.extend(sorted(p for p in (policy.parent/'managed-settings.d').glob('*.json') if not p.name.startswith('.')))
    return list(dict.fromkeys(paths))

ON={'1','true','yes','on'}
OFF={'0','false','no','off'}
MODEL_VARIABLE=re.compile(r'ANTHROPIC_(?:MODEL|SMALL_FAST_MODEL|DEFAULT_MODEL|(?:DEFAULT_(?:FABLE|HAIKU|OPUS|SONNET)_MODEL|CUSTOM_MODEL_OPTION)(?:_NAME|_DESCRIPTION|_SUPPORTED_CAPABILITIES)?)')
# Request or tool preferences: they can change price or behaviour, never whose account is used.
PREFERENCE=re.compile(r'DISABLE_PROMPT_CACHING(?:_[A-Z]+)?|ANTHROPIC_BETAS|ANTHROPIC_BEDROCK_SERVICE_TIER|AWS_PAGER|AWS_SDK_LOAD_CONFIG')
REVIEWED=('apiKeyHelper','model','modelOverrides','forceLoginMethod','forceLoginOrgUUID','forceLoginGatewayUrl','policyHelper','awsAuthRefresh','awsCredentialExport')
MATCHES='same as this profile'
ELSEWHERE='names a model in a different AWS account or region'

def same_folder(a,b):
    try:
        if os.path.samefile(a,b): return True
    except (OSError,ValueError): pass
    return os.path.normcase(os.path.normpath(a))==os.path.normcase(os.path.normpath(b))

def other_account_model(value,p):
    """True when a Bedrock model address (ARN) names a different AWS account or region from the profile."""
    found=re.match(r'arn:aws[a-z-]*:bedrock:([^:]*):([^:]*):',value) if isinstance(value,str) else None
    if not found: return False
    region,account=found.groups()
    return p['kind']!='bedrock' or bool(region and region!=p['region']) or bool(account and account!=p['account_id'])

def refreshes_this_profile(command,p):
    """True only for the documented single-sign-on refresh of this exact AWS profile."""
    try: words=shlex.split(command) if isinstance(command,str) else []
    except ValueError: return False
    name=p.get('aws_profile')
    return p['kind']=='bedrock' and words in (['aws','sso','login'],['aws','sso','login','--profile',name],['aws','sso','login',f'--profile={name}'])

def review_setting(key,value,p):
    """(problem, note) for one top-level setting; at most one is text."""
    if key=='model' and not p.get('model') and other_account_model(value,p): return ELSEWHERE,None
    if key=='modelOverrides':
        if not isinstance(value,dict) or any(other_account_model(v,p) for v in value.values()): return ELSEWHERE,None
        return None,'maps model names to provider models; check they are available on this route'
    if key=='policyHelper': return 'runs a company program whose policy this kit cannot see',None
    if key=='model': return None,'not used: this profile names its own model' if p.get('model') else 'this saved model will be used; check it is available on this route'
    if key=='forceLoginMethod' and p['kind']=='subscription' and value=='claudeai': return None,MATCHES
    if key=='forceLoginOrgUUID' and p['kind']=='subscription':
        allowed=[x.casefold() for x in (value if isinstance(value,list) else [value]) if isinstance(x,str)]
        if p['organization_id'].casefold() in allowed: return None,MATCHES
    if key=='awsAuthRefresh' and refreshes_this_profile(value,p): return None,MATCHES
    return 'can change the login, key or account used',None

def review_env(key,value,p,env,store):
    """(problem, note) for one settings `env` entry. The client lets these replace what the launcher sets."""
    text=str(value)
    if key=='CLAUDE_CONFIG_DIR':
        # The normal folder named here can select a different saved login, so only a profile's own folder matches.
        return (None,MATCHES) if key in env and os.path.isabs(text) and same_folder(text,store) else ('can point to a different Claude folder or saved login',None)
    if key in env:
        same=text==env[key] or (key.startswith('CLAUDE_CODE_USE_') and text.lower() in ON)
        return (None,MATCHES) if same else ('differs from this profile and would replace it',None)
    # The key itself is added to the child later; a blank value here would erase it.
    needed={'api':'ANTHROPIC_API_KEY','foundry':'ANTHROPIC_FOUNDRY_API_KEY'}.get(p['kind'])
    if key!=needed and (not text or (key.startswith('CLAUDE_CODE_USE_') and text.lower() in OFF)): return None,'switched off or blank'
    if (key.startswith('AWS_') and p['kind']!='bedrock') or (key.startswith('AZURE_') and p['kind']!='foundry'): return None,'not used by this route; other tools may use it'
    if PREFERENCE.fullmatch(key): return None,'can change price or behaviour, not the account'
    if key=='ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION' and text==p.get('region'): return None,MATCHES
    if MODEL_VARIABLE.fullmatch(key) and other_account_model(text,p): return ELSEWHERE,None
    if MODEL_VARIABLE.fullmatch(key): return None,'chooses a model; check it is available on this route'
    return 'can change the provider, key or account used',None

def review_settings(paths,p,env):
    """Sort settings into conflicts, which stop a launch, and notes. Key names only, never values."""
    conflicts=[];notes=[]
    store=env.get('CLAUDE_CONFIG_DIR') or str(home_dir(env)/'.claude')
    for path in paths:
        if not path.exists(): continue
        data=read_json(path)
        if not isinstance(data,dict): raise SafeError('Settings object has unsupported structure.')
        entries=data.get('env',{})
        if not isinstance(entries,dict): raise SafeError('Settings env has unsupported structure.')
        found=[(key,*review_setting(key,data[key],p)) for key in REVIEWED if key in data]
        found+=[('env.'+key,*review_env(key,value,p,env,store)) for key,value in entries.items() if routing_key(key) or key=='CLAUDE_CONFIG_DIR']
        for key,problem,note in found:
            if problem: conflicts.append({'file':str(path),'key':key,'reason':problem})
            else: notes.append({'file':str(path),'key':key,'note':note})
    return conflicts,notes

PLAIN_ARGUMENT=re.compile(r'[A-Za-z0-9@_.-][A-Za-z0-9@_.:/\[\]-]*')

def resolve_command(command):
    """Windows starts only a real file, so find claude.exe or az.cmd on PATH first.

    A .cmd/.bat launcher is run through the Windows command interpreter, which
    gives some characters a meaning. Such launchers only ever receive plain values.
    """
    if not IS_WINDOWS: return list(command)
    found=shutil.which(command[0])
    if not found: raise SafeError(command[0]+' was not found on PATH. Install it from its official source, reopen the terminal and retry.')
    if found.lower().endswith(('.cmd','.bat')) and not all(PLAIN_ARGUMENT.fullmatch(a) for a in command[1:]):
        raise SafeError(command[0]+' is a batch launcher on this computer, so values passed to it may only use letters, digits and . _ - : / @ [ ]. Nothing was started.')
    return [found,*command[1:]]

def run_json(args,env,cwd,accept=(0,)):
    """Run an identity command. `accept` lists exit codes whose output is still a usable reply."""
    args=resolve_command(args)
    try: result=subprocess.run(args,env=env,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=35,check=False)
    except (OSError,subprocess.TimeoutExpired): raise SafeError('Identity check unavailable or timed out; no fallback attempted.')
    if result.returncode not in accept: raise SafeError('Identity check failed. Inspect provider login separately; no fallback attempted.')
    try: return json.loads(result.stdout)
    except ValueError: raise SafeError('Identity output schema is unsupported; inspect official authentication status manually.')

def check_subscription(result,p):
    """Every branch stops the launch. Messages name the problem, never the account found."""
    if not isinstance(result,dict) or not isinstance(result.get('loggedIn'),bool):
        raise SafeError('This Claude CLI reports its sign-in status in a form the kit does not recognise. Update the CLI, then retry. Do not bypass this check.')
    if not result['loggedIn']:
        raise SafeError('The Claude CLI is not signed in. Run "claude auth login", choose the intended account, then retry. Signing in to Claude Desktop does not sign in the CLI.')
    # Older CLIs label a Console API key saved by /login as "claude.ai"; apiKeySource gives it away.
    if result.get('apiKeySource'):
        raise SafeError('The Claude CLI also has an API key, which can bill the Console instead of your subscription. Run "claude auth logout", then "claude auth login" with the subscription account, and retry.')
    if result.get('authMethod')!='claude.ai' or result.get('apiProvider','firstParty')!='firstParty':
        raise SafeError('The Claude CLI is signed in, but not with a Claude subscription. Run "claude auth login" with the subscription account, then retry.')
    if not isinstance(result.get('email'),str) or not isinstance(result.get('orgId'),str):
        raise SafeError('The Claude CLI is signed in but does not report its email and organisation ID, so the account cannot be confirmed. Sign in again or update the CLI, then retry. Do not bypass this check.')
    if result['email'].casefold()!=p['email'].casefold():
        raise SafeError('The Claude CLI is signed in with a different email from this profile. Sign in with the intended account, or correct the profile.')
    if result['orgId'].casefold()!=p['organization_id'].casefold():
        raise SafeError('The email matches, but the Claude CLI is using a different organisation from this profile. Sign in again and choose the intended organisation, or correct organization_id.')

def verify_identity(p,env,project):
    if p['kind']=='bedrock':
        r=run_json(['aws','sts','get-caller-identity','--profile',p['aws_profile'],'--region',p['region'],'--output','json','--no-cli-pager'],env,project)
        if not isinstance(r,dict) or r.get('Account')!=p['account_id'] or r.get('Arn')!=p['principal_arn']: raise SafeError('AWS account or principal mismatch; stopped.')
    elif p['kind']=='foundry':
        # Verify default too: an explicit-subscription read alone does not prove SDK identity.
        r=run_json(['az','account','show','--output','json'],env,project)
        if not isinstance(r,dict) or r.get('id')!=p['subscription_id'] or r.get('tenantId')!=p['tenant_id'] or not isinstance(r.get('user'),dict) or not isinstance(r['user'].get('name'),str) or r['user']['name'].casefold()!=p['azure_account'].casefold(): raise SafeError('Azure default account, tenant or subscription mismatch; stopped without changing it.')
    elif p['kind']=='subscription':
        result=run_json(['claude','auth','status','--json'],env,project,accept=(0,1))  # exit 1 means signed out
        folder=config_folder(p,env)
        try: check_subscription(result,p)
        except SafeError as error:
            if not folder: raise
            raise SafeError(str(error)+' This profile has its own Claude folder, so set CLAUDE_CONFIG_DIR to its config_dir before any "claude auth" command; the switching guide shows how.')
        # Claude Code 2.1.268 and later also report the folder they used.
        if folder and isinstance(result.get('configDirectory'),str) and not same_folder(result['configDirectory'],folder):
            raise SafeError('The Claude CLI is not using the folder in config_dir. Update the CLI, then retry.')

def load_key(p,source):
    if 'key_env' in p: value=source.get(p['key_env'],'')
    else:
        if sys.platform!='darwin': raise SafeError('Keychain credential source requires macOS. On Linux and Windows use a key_env reference, with --ask-key if the variable is not loaded.')
        try:
            result=subprocess.run(['security','find-generic-password','-s',p['keychain_service'],'-a',p['keychain_account'],'-w'],capture_output=True,text=True,timeout=30)
        except (OSError,subprocess.TimeoutExpired): raise SafeError('Keychain lookup failed or needs user interaction.')
        value=result.stdout.strip() if result.returncode==0 else ''
    if not value or '\n' in value or '\x00' in value: raise SafeError('Referenced credential is missing or invalid; no secret was printed.')
    return value

def prompt_key():
    if not sys.stdin.isatty() or not sys.stderr.isatty():raise SafeError('--ask-key requires an interactive terminal with hidden input. Never pipe a key into this command.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',getpass.GetPassWarning)
            value=getpass.getpass('API key (hidden; used for this launch only, not saved): ')
    except (EOFError,KeyboardInterrupt,getpass.GetPassWarning):raise SafeError('Hidden credential entry cancelled or unavailable; no client launched.')
    if not value or '\n' in value or '\x00' in value:raise SafeError('Credential input is empty or invalid; no client launched.')
    return value


def launch(args):
    config=read_json(args.config)
    if not isinstance(config,dict) or not isinstance(config.get('profiles'),dict) or config.get('version')!=1: raise SafeError('The profile file must have version 1 and a profiles object. Run check-config for details.')
    if args.profile not in config['profiles']: raise SafeError('No profile has that name in this file. Names in it: '+(', '.join(n for n in config['profiles'] if re.fullmatch(r'[a-z0-9][a-z0-9-]{0,47}',n) and not looks_like_secret(n)) or 'none')+'.')
    p=validate_profile(config['profiles'][args.profile])
    if getattr(args,'ask_key',False) and (p['kind'] not in ('api','foundry') or 'key_env' not in p):raise SafeError('--ask-key is only for API/Foundry profiles using a key_env reference.')
    project=Path(args.project).expanduser().resolve()
    if not project.is_dir(): raise SafeError('The --project folder does not exist. Check the path. If the original folder was moved or deleted, find or restore it first; do not use a different folder in its place.')
    env=child_environment(os.environ,p)
    conflicts,notes=review_settings(settings_paths(project,env),p,env)
    folder=config_folder(p,os.environ)
    notes+=[{'shell_variable':name,'note':'not passed on; to keep this model choice, put it in the profile as '+field}
            for field,name in PINS.items() if field in FIELDS[p['kind']] and os.environ.get(name) and name not in env]
    if folder and not folder.is_dir(): notes.append({'profile_field':'config_dir','note':'this folder does not exist yet; create it and sign in there before launching'})
    if not folder and env.get('CLAUDE_CONFIG_DIR'): notes.append({'shell_variable':'CLAUDE_CONFIG_DIR','note':'set in this terminal, so that folder is used instead of the normal one'})
    command=['claude']
    if p.get('model'): command+=['--model',p['model']]
    if args.resume: command+=['--resume',args.resume]
    plan={'mode':'execute' if args.execute else 'preview','profile':args.profile,'kind':p['kind'],'project':str(project),
          'command':command,'credential_source':'reference only' if p['kind'] in ('api','foundry') else 'provider login',
          'claude_folder':env.get('CLAUDE_CONFIG_DIR') or 'normal','conflicts':conflicts,'notes':notes,'desktop':'unchanged: use the Desktop guide','identity':'checked next, before Claude starts' if args.execute else 'not checked in a preview',
          'history':'separate folder: sessions from other Claude folders do not appear here' if folder else 'same config directory; no migration or session copy','environment':'routing variables replaced only in child; inherited non-routing tools/hooks retain their existing configuration'}
    print(json.dumps(plan,indent=2))
    if conflicts: raise SafeError('Conflicting settings require review before launching: each key listed under conflicts could change the account, provider or key. No settings were changed.')
    if not args.execute: return
    if not args.confirm_idle: raise SafeError('Confirm no task is running before switching: --confirm-idle. The tool cannot prove Desktop is idle.')
    if p['kind'] in ('bedrock','foundry') and not args.reviewed_provider_policy: raise SafeError('Read your provider/profile guardrails first, then pass --reviewed-provider-policy.')
    if folder and not folder.is_dir(): raise SafeError('The folder in config_dir does not exist yet. Create it and sign in there once; the switching guide shows how.')
    if not shutil.which('claude'): raise SafeError('Claude CLI not found. Install from the official source or use Desktop guidance.')
    runnable=resolve_command(command)
    verify_identity(p,env,project)
    if p['kind'] in ('api','foundry'):
        key=prompt_key() if getattr(args,'ask_key',False) else load_key(p,os.environ)
        if 'key_env' in p: env.pop(p['key_env'],None)
        env['ANTHROPIC_API_KEY' if p['kind']=='api' else 'ANTHROPIC_FOUNDRY_API_KEY']=key
    # Do not pass arbitrary extra CLI flags, provider fallbacks or shell commands.
    print('Launching terminal Claude. Verify its provider/model before submitting work. Desktop remains unchanged.',flush=True)
    raise SystemExit(subprocess.call(runnable,cwd=project,env=env))

def iter_files(paths,suffix=None):
    found=set()
    for raw in paths:
        p=Path(raw).expanduser().absolute()
        if is_link(p) or not p.exists(): raise SafeError('Source is missing or a link. Select the verified original path explicitly.')
        if p.is_file(): candidates=[p]
        elif p.is_dir():
            candidates=[]
            for folder,dirs,files in os.walk(p,followlinks=False):
                dirs[:]=sorted(d for d in dirs if not is_link(Path(folder)/d))
                candidates.extend(Path(folder)/n for n in sorted(files) if not is_link(Path(folder)/n))
        else: raise SafeError('Only regular files/directories are supported.')
        for f in candidates:
            if f.is_file() and (suffix is None or f.suffix==suffix): found.add(f)
    return sorted(found)

def digest(path,limit=None):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        while limit is None or limit>0:
            chunk=f.read(min(1024*1024,limit) if limit is not None else 1024*1024)
            if not chunk: break
            h.update(chunk)
            if limit is not None: limit-=len(chunk)
    return h.hexdigest()

def snapshot(paths):
    records=[]
    for p in iter_files(paths):
        before=p.stat(); sha=digest(p); after=p.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns): raise SafeError('A source changed during inventory. Wait for idle and retry; no stable snapshot claimed.')
        records.append({'path':str(p),'bytes':before.st_size,'sha256':sha})
    return {'version':1,'created':datetime.now(timezone.utc).isoformat(),'roots':[str(Path(p).expanduser().absolute()) for p in paths],
            'meaning':'metadata and hashes only; NOT a backup, transcript transfer, or proof of semantic continuity; links and junctions below roots excluded', 'files':records}

def compare_snapshot(baseline):
    if baseline.get('version')!=1: raise SafeError('Unsupported manifest version.')
    counts={k:0 for k in ('unchanged','appended','changed','missing','new')}; results=[]
    known=set()
    for r in baseline['files']:
        p=Path(r['path']); known.add(p)
        if not p.exists(): state='missing'
        elif is_link(p) or not p.is_file(): state='changed'
        elif digest(p)==r['sha256']: state='unchanged'
        elif p.stat().st_size>r['bytes'] and digest(p,r['bytes'])==r['sha256']: state='appended'
        else: state='changed'
        counts[state]+=1; results.append({'path':str(p),'state':state})
    for root in baseline['roots']:
        if Path(root).exists() and not is_link(root):
            for p in iter_files([root]):
                if p not in known: counts['new']+=1; known.add(p); results.append({'path':str(p),'state':'new'})
    return {'counts':counts,'files':results,'meaning':'Byte comparison only. Appended history still needs resume/context verification.'}

def handoff(args):
    project=Path(args.project).expanduser().resolve()
    if not project.is_dir(): raise SafeError('Original project folder missing; no alternative directory will be substituted.')
    refs=iter_files(args.sources)
    output={'version':1,'title':args.title,'project':str(project),'source_references':[str(p) for p in refs],
            'goal':'FILL IN: current objective','last_verified_state':'FILL IN: evidence and date',
            'decisions':[],'pending_actions':[],'constraints':[],'memory_and_rules':[],
            'tools_and_auth_references':[], 'relationships':{'original_session_id':'FILL IN','parent_id':None,'project_group':'FILL IN','archived':False},
            'validation':{'original_files_unchanged':'not checked','resumed_in_desktop':'not checked','context_understood':'not checked'},
            'notice':'Keep private. Add credential LOCATION references only, never values. This handoff does not automatically import native sessions.'}
    private_json(args.output,output)
    print('Created a small reference handoff. Fill its context fields before continuing in the destination app.')

def valid_counter(value):
    return isinstance(value,int) and not isinstance(value,bool) and value>=0

def number(value):
    return value if valid_counter(value) else 0

def valid_usage(u,kind):
    required=('input_tokens','output_tokens') if kind=='claude' else ('input_tokens','cached_input_tokens','output_tokens')
    optional=('cache_read_input_tokens','cache_creation_input_tokens') if kind=='claude' else ()
    return all(valid_counter(u.get(k)) for k in required) and all(valid_counter(u[k]) for k in optional if k in u)

def usage_report(paths,kind,since):
    files=iter_files(paths,'.jsonl'); records={}; malformed=0; skipped=0; resets=0; baselines=0; schema_skips=0
    for file in files:
        prev=None
        with open(file,encoding='utf-8',errors='replace') as f:
            for line_no,line in enumerate(f,1):
                try: row=json.loads(line)
                except ValueError: malformed+=1; continue
                if not isinstance(row,dict): malformed+=1; continue
                stamp=parse_time(row.get('timestamp'))
                if kind=='claude':
                    msg=row.get('message')
                    if row.get('type')!='assistant' or not isinstance(msg,dict) or not isinstance(msg.get('usage'),dict) or not msg.get('id'): continue
                    if not stamp or stamp<since: skipped+=1; continue
                    u=msg['usage']
                    if not valid_usage(u,kind): schema_skips+=1; continue
                    key=str(msg['id'])
                    val={'input':number(u.get('input_tokens'))+number(u.get('cache_read_input_tokens'))+number(u.get('cache_creation_input_tokens')),
                         'cache':number(u.get('cache_read_input_tokens')),'output':number(u.get('output_tokens')),
                         'model':str(msg.get('model','unknown')),'day':stamp.date().isoformat()}
                    if key in records:
                        for field in ('input','cache','output'): val[field]=max(val[field],records[key][field])
                    records[key]=val
                else:
                    payload=row.get('payload',{})
                    if not isinstance(payload,dict) or payload.get('type')!='token_count': continue
                    info=payload.get('info') or {}
                    if not isinstance(info,dict): continue
                    u=info.get('total_token_usage')
                    if not isinstance(u,dict) or not valid_usage(u,kind) or not stamp: schema_skips+=1; continue
                    cur=(number(u.get('input_tokens')),number(u.get('cached_input_tokens')),number(u.get('output_tokens')))
                    old=prev; prev=cur
                    if old is None: baselines+=1; continue
                    if any(c<b for c,b in zip(cur,old)): resets+=1; continue
                    if not stamp or stamp<since or cur==old: continue
                    key=(str(file),line_no)
                    records[key]={'input':cur[0]-old[0],'cache':cur[1]-old[1],'output':cur[2]-old[2], 'model':'unattributed-codex','day':stamp.date().isoformat()}
    totals=Counter(); models=defaultdict(Counter); days=defaultdict(Counter)
    for r in records.values():
        for k in ('input','cache','output'): totals[k]+=r[k]; models[r['model']][k]+=r[k]; days[r['day']][k]+=r[k]
    rate=round(100*totals['cache']/totals['input'],2) if totals['input'] else None
    total=totals['input']+totals['output']
    flags=[]
    if rate is not None and rate<85: flags.append('Cache hit rate below 85%; inspect repeated model/tool/instruction changes before changing TTL.')
    if rate is not None and rate>100: flags.append('Cache counters inconsistent; treat this report as incomplete.')
    premium={name:round(100*(v['input']+v['output'])/total,2) for name,v in models.items() if total and any(x in name.lower() for x in ('opus','fable'))}
    # A request can be part of a multi-request prompt; this is a lower-bound review signal.
    big=sum(1 for r in records.values() if total and (r['input']+r['output'])/total>.02)
    if big: flags.append(f'{big} recorded request/delta entries exceed 2% of observed tokens. These are not complete user-prompt totals.')
    if premium: flags.append('Review premium-model shares against the work performed; high cost cannot be inferred from token share alone.')
    return {'version':1,'source':kind,'since':since.isoformat(),'status':('partial-data' if malformed or schema_skips or resets else 'observed-data') if records else 'insufficient-data',
            'files_read':len(files),'requests':len(records) if kind=='claude' else None,'usage_delta_entries':len(records) if kind=='codex' else None,
            'input_tokens':totals['input'],'cached_input_tokens':totals['cache'],'output_tokens':totals['output'],'cache_hit_percent':rate,
            'model_tokens':dict(models),'daily_tokens':dict(days),'premium_model_token_percent':premium,'large_entries':big,
            'subagent_usage':'not reliably attributable by these adapters; inspect native session report',
            'single_prompt_totals':'not reconstructed; request/delta flags are a partial signal',
            'malformed_lines':malformed,'skipped_usage_records':schema_skips,'skipped_claude_requests':skipped,'codex_initial_baselines_excluded':baselines,'counter_resets_excluded':resets,
            'flags':flags,'billing':'No dollar estimate. Compare provider console period, organisation, credits and cap separately.',
            'limits':['Local schema adapters may miss usage; forks can repeat cumulative history. Select non-overlapping source files.',
                      'Claude deduplicates message IDs; Codex excludes the initial cumulative baseline and decreases.',
                      'Missing timestamps or unknown schemas are not proof of zero use. Includes no transcript contents.']}

def install_skill(target,apply):
    target=Path(target).expanduser().absolute(); dest=target/'ai-workbench'
    if dest.exists() or is_link(dest): raise SafeError('Skill destination already exists. Review it; this command never overwrites.')
    if apply:
        target.mkdir(parents=True,exist_ok=True)
        # Copy this small self-contained skill package, never an app store or repository.
        shutil.copytree(SKILL,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    return {'action':'installed' if apply else 'preview','source':str(SKILL),'destination':str(dest),'scope':'one skill with its own docs, templates and script; no hooks, MCPs or credentials'}

def transcript_retention(env):
    """How long the terminal client keeps old sessions, from the user settings file only."""
    report={'days':30,'source':'client default','checked':'user settings file only; project or managed settings can differ',
            'notice':'Claude Code deletes terminal sessions unused for longer than this, without a message. Raise cleanupPeriodDays to keep them. See the continuity guide.'}
    try:
        path=settings_paths(home_dir(env),env)[0]
        data=read_json(path) if path.exists() else {}
    except SafeError: return {**report,'days':None,'source':'user settings file could not be read'}
    days=data.get('cleanupPeriodDays') if isinstance(data,dict) else None
    if days is None: return report
    if type(days) is not int or days<1: return {**report,'days':None,'source':'cleanupPeriodDays is not a whole number of 1 or more'}
    if days>30: report['notice']='Claude Code deletes terminal sessions unused for longer than this, without a message.'
    return {**report,'days':days,'source':'user settings file'}

def doctor():
    total,used,free=shutil.disk_usage(Path.home())
    report={'kit_version':VERSION,'python':sys.version.split()[0],'platform':sys.platform,
            'executables':{x:bool(shutil.which(x)) for x in ('claude','codex','aws','az')},
            'disk_free_gib':round(free/1024**3,1),'disk_warning':free<10*1024**3,
            'inherited_routing_variable_names':sorted(k for k in os.environ if routing_key(k)),
            'custom_claude_store':bool(os.environ.get('CLAUDE_CONFIG_DIR')),
            'terminal_session_retention':transcript_retention(os.environ),
            'checks_not_done':['login/plan/billing','Desktop mode','session visibility','model availability'],
            'notice':'Offline inventory only. No app was installed, started, updated, or reconfigured.'}
    if IS_WINDOWS:
        report['windows']={'git_for_windows':bool(shutil.which('git')),
            'notes':['Git for Windows is optional: without it the Claude CLI uses PowerShell as its shell tool.',
                     'Files this kit writes take the permissions of their folder; keep them under your user profile.',
                     'For --ask-key use PowerShell or Windows Terminal; Git Bash cannot hide typed input.',
                     'Inside WSL, follow the Linux instructions instead.']}
    return report

def codex_review(args):
    import tomllib
    path=Path(args.config).expanduser()
    try:
        with open(path,'rb') as f: cfg=tomllib.load(f)
    except (OSError,ValueError): raise SafeError('Cannot read Codex TOML; no changes made.')
    fields=('model','model_reasoning_effort','service_tier','model_provider','profile')
    safe={k:cfg[k] for k in fields if isinstance(cfg.get(k),(str,int,bool))}
    print(json.dumps({'settings':safe,'profile_names':list(cfg.get('profiles',{})), 'changed':False,
       'recommendations':['Choose a currently available economical coding model for new routine work.',
                          'Use medium effort for routine work; increase it when task complexity warrants it.',
                          'Inspect the app speed/service-tier label and price before opting into premium speed.',
                          'Preserve provider, authentication, safety permissions and existing sessions.',
                          'Native caching is automatic; do not add keepalive prompts or a caching proxy.'],
       'limitations':'CLI TOML does not prove the effective Desktop model or billing route.'},indent=2))

def parser():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--version',action='version',version=VERSION)
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor',help='Offline prerequisite inventory; changes nothing')
    q=sub.add_parser('configure',help='Guided nonsecret profile setup; writes only after typing save'); q.add_argument('--output',default=str(Path.home()/'.config/ai-workbench/profiles.json'))
    q=sub.add_parser('check-config',help='Offline profile validation without credentials or provider calls'); q.add_argument('--config',required=True)
    q=sub.add_parser('init',help='Create a profile template, never overwrite'); q.add_argument('--output',required=True)
    q=sub.add_parser('launch',help='Preview a terminal wrapper; Desktop is unchanged')
    q.add_argument('profile'); q.add_argument('--config',required=True); q.add_argument('--project',required=True); q.add_argument('--resume')
    q.add_argument('--ask-key',action='store_true',help='With --execute, enter API/Foundry key privately for this launch only; requires key_env profile')
    q.add_argument('--execute',action='store_true'); q.add_argument('--confirm-idle',action='store_true'); q.add_argument('--reviewed-provider-policy',action='store_true')
    q=sub.add_parser('snapshot',help='Save hashes and path references, not copies'); q.add_argument('paths',nargs='+'); q.add_argument('--output',required=True)
    q=sub.add_parser('compare',help='Compare an earlier manifest'); q.add_argument('manifest'); q.add_argument('--output')
    q=sub.add_parser('handoff',help='Create a context handoff skeleton with references'); q.add_argument('--project',required=True); q.add_argument('--title',required=True); q.add_argument('--sources',nargs='+',required=True); q.add_argument('--output',required=True)
    q=sub.add_parser('usage',help='Read selected local JSONL metadata; never call a model'); q.add_argument('paths',nargs='+'); q.add_argument('--source',choices=['claude','codex'],required=True); q.add_argument('--days',type=int,default=7); q.add_argument('--output',required=True)
    q=sub.add_parser('install-skill',help='Preview installation of the self-contained AI skill'); q.add_argument('--target',required=True); q.add_argument('--apply',action='store_true')
    q=sub.add_parser('codex-review',help='Read selected nonsecret settings from a Codex TOML'); q.add_argument('--config',required=True)
    return p

def main():
    for stream in (sys.stdout,sys.stderr):
        # A legacy Windows code page cannot show every character; never crash on output.
        if hasattr(stream,'reconfigure'): stream.reconfigure(errors='replace')
    args=parser().parse_args()
    try:
        if args.command=='doctor': print(json.dumps(doctor(),indent=2))
        elif args.command=='configure': configure(args)
        elif args.command=='check-config':
            report=check_config(args.config); print(json.dumps(report,indent=2)); return 0 if report['valid'] else 2
        elif args.command=='init': private_json(args.output,read_json(SKILL/'assets/profiles.example.json')); print('Created private profile template. Replace placeholders for only the routes you use.')
        elif args.command=='launch': launch(args)
        elif args.command=='snapshot': private_json(args.output,snapshot(args.paths)); print('Created reference manifest; no source files copied.')
        elif args.command=='compare':
            report=compare_snapshot(read_json(args.manifest))
            if args.output: private_json(args.output,report); print('Saved the comparison. '+', '.join(f'{k}: {v}' for k,v in report['counts'].items())+'.')
            else: print(json.dumps(report,indent=2))
            if report['counts']['changed'] or report['counts']['missing']: return 3
        elif args.command=='handoff': handoff(args)
        elif args.command=='usage':
            if not 1<=args.days<=366: raise SafeError('days must be between 1 and 366.')
            report=usage_report(args.paths,args.source,datetime.now(timezone.utc)-timedelta(days=args.days)); private_json(args.output,report)
            print('Saved private token metadata. Provider billing and native session review are still required.')
        elif args.command=='install-skill': print(json.dumps(install_skill(args.target,args.apply),indent=2))
        elif args.command=='codex-review': codex_review(args)
        return 0
    except (SafeError,OSError) as e:
        # Avoid raw subprocess outputs; exceptions from app/auth payloads are never emitted.
        print('Stopped: '+(str(e) if isinstance(e,SafeError) else 'Local filesystem operation failed; check paths and permissions.'),file=sys.stderr)
        return 2

if __name__=='__main__': raise SystemExit(main())
