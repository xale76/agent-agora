"""Local setup assistant. Never reads or stores provider tokens."""
import json, os, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
KEYS = ('OPENAI_API_KEY','CODEX_API_KEY','ANTHROPIC_API_KEY','ANTHROPIC_AUTH_TOKEN','CLAUDE_CODE_USE_BEDROCK','CLAUDE_CODE_USE_VERTEX','CLAUDE_CODE_USE_FOUNDRY')

def clean_env():
    return {k:v for k,v in os.environ.items() if k not in KEYS}

def args_for(exe, args):
    if os.name == 'nt' and exe.lower().endswith(('.cmd','.bat')):
        return ['cmd.exe','/d','/s','/c',subprocess.list2cmdline([exe,*args])]
    return [exe,*args]

def run(exe,args,capture=True):
    return subprocess.run(args_for(exe,args),env=clean_env(),cwd=ROOT,text=True,encoding='utf-8',errors='replace',capture_output=capture,timeout=20 if capture else None)

def inspect(agent, cfg):
    exe=shutil.which(cfg.get(agent+'_command',agent))
    result={'installed':bool(exe),'version':'','auth':'unknown'}
    if not exe: return result
    try:
        v=run(exe,['--version']); result['version']=v.stdout.strip()[:200] if v.returncode==0 else ''
        a=run(exe,['auth','status'] if agent=='claude' else ['login','status'])
        if agent=='claude':
            d=json.loads(a.stdout); result['auth']='subscription' if d.get('loggedIn') and d.get('authMethod')=='claude.ai' else ('other' if d.get('loggedIn') else 'not_logged_in')
            result['plan']=str(d.get('subscriptionType') or '')[:80]
        else:
            t=(a.stdout+' '+a.stderr).lower()
            result['auth']='subscription' if a.returncode==0 and 'chatgpt' in t else ('other' if a.returncode==0 else 'not_logged_in' if 'not logged' in t else 'unknown')
    except (OSError,ValueError,subprocess.TimeoutExpired): pass
    return result

def status(cfg):
    return {'agents':{a:inspect(a,cfg) for a in ('claude','codex')},'ignored_env':[k for k in KEYS if os.environ.get(k)]}

def main():
    cfg=json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
    print('AgentAgora | Local CLI setup\nNo credentials are collected by this application.\nProvider terms and account limits apply. See README.\n')
    for agent,pkg in [('claude','@anthropic-ai/claude-code'),('codex','@openai/codex')]:
        d=inspect(agent,cfg); print(agent, json.dumps(d))
        if not d['installed'] and input('Install official CLI globally with npm? [y/N] ').strip().lower()=='y':
            npm=shutil.which('npm')
            if not npm: print('Install Node.js/npm first.'); continue
            if run(npm,['install','-g',pkg],False).returncode: print('Installation failed.'); continue
        d=inspect(agent,cfg)
        if d['installed'] and d['auth']!='subscription':
            print('Authenticate separately using the official client in your own terminal, if permitted by your provider:')
            print('claude auth login' if agent=='claude' else 'codex login')
        elif d['installed']: print('Confirm account and plan in the official CLI using /status.')
    print('\nFinal status:',json.dumps(status(cfg),indent=2))
    print('For authentication changes, run the official CLI commands yourself, then rerun setup. No automatic logout or credential changes.')
if __name__=='__main__': main()
