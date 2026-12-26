"""Native Git control for treatment-relative, scope-checked scoring diffs."""
import hashlib
import json
from pathlib import Path
import tempfile
from git_exposure_replay import git,init,commit

ARMS={'A':'treatment FULL\nrule one\nrule two\n',
      'B':'treatment RELATED\nrule one\n','C':'treatment MINIMAL\n'}


def changed(root,base,head):
    raw=git(root,'diff','--no-renames','--name-only','-z',base,head,'--').stdout
    return tuple(sorted(x.decode('utf-8') for x in raw.split(b'\0') if x))


def raw_diff(root,base,head,*,force_text=False):
    options=['--text'] if force_text else []
    return git(root,'diff',*options,'--no-ext-diff','--no-textconv','--no-renames','--no-color',
               '--src-prefix=a/','--dst-prefix=b/',base,head,'--').stdout


def require_ordinary_text(root,revision,path):
    # Query exact tree data, not the scorer working tree's attributes or filters.
    raw=git(root,'ls-tree','-z',revision,'--',':(literal)'+path).stdout
    if not raw:
        return  # Additions/deletions are represented by absence on one side.
    rows=[x for x in raw.split(b'\0') if x]
    if len(rows)!=1:
        raise ValueError('ambiguous path in scoring tree')
    header,name=rows[0].split(b'\t',1)
    mode,kind,oid=header.split()
    if name!=path.encode('utf-8') or mode not in (b'100644',b'100755') or kind!=b'blob':
        raise ValueError('scoring view requires an ordinary file')
    oid=oid.decode('ascii')
    if int(git(root,'cat-file','-s',oid).stdout)>1024*1024:
        raise ValueError('scoring fixture text budget exceeded')
    data=git(root,'cat-file','blob',oid).stdout
    if b'\0' in data:
        raise ValueError('binary scoring content is outside this text-only fixture')
    data.decode('utf-8')


def strip_index_headers(patch):
    return b'\n'.join(line for line in patch.split(b'\n') if not line.startswith(b'index '))


def projected_diff(root,base,head,allowed):
    # Do not clip the candidate to an allowlist before checking scope.
    # The fixture has ordinary text files only, so remove index headers,
    # not line contents or names. This is not a universal anonymizer.
    paths=changed(root,base,head)
    if not set(paths)<=set(allowed):
        raise ValueError('candidate changed an independently disallowed path')
    for path in paths:
        for revision in (base,head):
            require_ordinary_text(root,revision,path)
    # Git attributes can mark an ordinary source file binary. Do not allow
    # those summaries to collapse two distinct candidate code changes.
    return strip_index_headers(raw_diff(root,base,head,force_text=True))


def attribute_replay():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)/'fixture';init(root)
        (root/'app.py').write_text('label = "old"\n',encoding='utf-8')
        commit(root,'base');base=git(root,'rev-parse','HEAD').stdout.decode().strip()
        heads=[]
        for text in ('label = "right"\n','label = "wrong"\n','bad\0data'):
            git(root,'checkout','--quiet','--detach',base)
            (root/'app.py').write_bytes(text.encode('utf-8'));commit(root,'candidate')
            heads.append(git(root,'rev-parse','HEAD').stdout.decode().strip())
        allowed={'app.py'}
        ordinary=[projected_diff(root,base,h,allowed) for h in heads[:2]]
        # This is scorer-side worktree metadata, not a candidate path edit.
        (root/'.gitattributes').write_text('app.py -diff\n',encoding='utf-8')
        legacy=[strip_index_headers(raw_diff(root,base,h)) for h in heads[:2]]
        fixed=[projected_diff(root,base,h,allowed) for h in heads[:2]]
        refused=False
        try:projected_diff(root,base,heads[2],allowed)
        except ValueError:refused=True
        return {'legacy_collapsed':legacy[0]==legacy[1],
                'legacy_binary_summary':all(b'Binary files' in patch for patch in legacy),
                'ordinary_distinct':ordinary[0]!=ordinary[1],
                'fixed_matches_ordinary':fixed==ordinary,
                'binary_candidate_refused':refused,
                'all_paths_scoped':all(changed(root,base,h)==('app.py',) for h in heads)}


def replay():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)/'scoring-fixture';init(root)
        (root/'app.py').write_text('label = "old"\n',encoding='utf-8')
        (root/'guide.md').write_text(ARMS['A'],encoding='utf-8');commit(root,'common fixture')
        common=git(root,'rev-parse','HEAD').stdout.decode().strip()
        baselines={};heads={}
        for arm,text in ARMS.items():
            git(root,'checkout','--quiet','--detach',common)
            (root/'guide.md').write_text(text,encoding='utf-8')
            if arm!='A': commit(root,'baseline arm '+arm)
            base=git(root,'rev-parse','HEAD').stdout.decode().strip();baselines[arm]=base
            (root/'app.py').write_text('label = "new"\n',encoding='utf-8')
            commit(root,'candidate arm '+arm)
            heads[arm]=git(root,'rev-parse','HEAD').stdout.decode().strip()
        app_before={git(root,'show',f'{base}:app.py').stdout for base in baselines.values()}
        if len(app_before)!=1:raise ValueError('scored source baseline differs')
        rows=[];patches=[]
        for arm in ARMS:
            base,head=baselines[arm],heads[arm]
            patch=projected_diff(root,base,head,{'app.py'});patches.append(patch)
            common_diff=raw_diff(root,common,head)
            # Inspect only invented treatment canaries; no external file data.
            rows.append({'arm':arm,'common_diff_paths':list(changed(root,common,head)),
                         'relative_diff_paths':list(changed(root,base,head)),
                         'common_diff_has_treatment_text':b'treatment ' in common_diff,
                         'relative_diff_has_treatment_text':b'treatment ' in patch,
                         'relative_diff_sha256':hashlib.sha256(patch).hexdigest(),
                         'commit_message_has_arm':b'candidate arm ' in git(root,'show','-s','--format=%s',head).stdout})
        # Independent scope negative: same correct app result with forbidden guidance edit.
        git(root,'checkout','--quiet','--detach',heads['C'])
        (root/'guide.md').write_text('candidate changed guide\n',encoding='utf-8');commit(root,'scope violation')
        bad=git(root,'rev-parse','HEAD').stdout.decode().strip()
        refused=False
        try:projected_diff(root,baselines['C'],bad,{'app.py'})
        except ValueError:refused=True
        # Another actual code edit must not collapse to the target patch.
        git(root,'checkout','--quiet','--detach',baselines['B'])
        (root/'app.py').write_text('label = "wrong"\n',encoding='utf-8');commit(root,'different candidate')
        wrong=git(root,'rev-parse','HEAD').stdout.decode().strip()
        return {'git':git(root,'--version').stdout.decode().strip(),'rows':rows,
                'identical_relative_diffs':len(set(patches))==1,
                'scope_violation_refused':refused,
                'different_code_diff_distinguished':projected_diff(root,baselines['B'],wrong,{'app.py'})!=patches[0]}


if __name__=='__main__':print(json.dumps({**replay(),'attribute_control':attribute_replay()},indent=2))
