"""Claude PreToolUse policy for guarded project access. Not an OS sandbox."""
import json, os, sys
from pathlib import Path

def contained(path, root):
    try:
        resolved=path.resolve()
        return resolved.is_relative_to(root.resolve())
    except (OSError, RuntimeError, ValueError):
        return False

def decision(data, output, allow_write=False, allow_web=False):
    tool=data.get('tool_name'); args=data.get('tool_input')
    if not isinstance(args,dict): return False
    if tool in ('WebSearch','WebFetch'): return allow_web
    if tool not in ('Read','Glob','Grep','Edit','Write'): return False
    write=tool in ('Edit','Write')
    if write and not allow_write: return False
    raw=args.get('file_path') if tool in ('Read','Edit','Write') else args.get('path',str(output))
    if not isinstance(raw,str) or not raw or '\x00' in raw: return False
    try:
        p=Path(raw).expanduser()
        if not p.is_absolute(): p=output/p
        roots=(output,) if write else (output,output.parent/'attachments',output.parent/'workspace')
        if not any(contained(p,r) and not r.is_symlink() and r.resolve().parent==output.parent.resolve() for r in roots): return False
        if write and p.exists() and (p.is_symlink() or p.stat().st_nlink>1): return False
        # Never permit dot-prefixed control files or symlink/junction escapes.
        rel=p.resolve().relative_to(next(r.resolve() for r in roots if contained(p,r)))
        if any(part.startswith('.') for part in rel.parts): return False
        return True
    except (OSError,RuntimeError,ValueError,StopIteration): return False

if __name__=='__main__':
    try:
        output=Path(os.environ['AGENTAGORA_OUTPUT_DIR']).resolve()
        permitted=decision(json.load(sys.stdin),output,os.environ.get('AGENTAGORA_ALLOW_WRITE')=='1',os.environ.get('AGENTAGORA_ALLOW_WEB')=='1')
    except Exception: permitted=False
    if not permitted:
        print('AgentAgora: tool or path outside authorized project scope.',file=sys.stderr)
        sys.exit(2)
