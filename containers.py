"""Local Docker CLI for CloudForge-owned demo containers only."""
from pathlib import Path
import argparse
import json
import subprocess
import time
import uuid

ROOT=Path(__file__).resolve().parent
STATE=ROOT/'data'/'releases.json'
LABEL='cloudforge.local.owner'

def docker(*args):
    return subprocess.run(['docker',*args],cwd=ROOT,check=True,text=True,
                          stdout=subprocess.PIPE).stdout.strip()

def save(data):
    STATE.parent.mkdir(exist_ok=True)
    tmp=STATE.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2))
    tmp.replace(STATE)

def owned(data,release):
    ident=release['id']
    info=json.loads(docker('inspect','--type','container',ident))[0]
    if info['Config']['Labels'].get(LABEL)!=data['owner'] or info['Id']!=ident:
        raise RuntimeError('Container is outside this workspace')
    return ident

def healthy(ident):
    for _ in range(35):
        if docker('inspect','--format','{{.State.Health.Status}}',ident)=='healthy':
            return
        time.sleep(1)
    raise TimeoutError('Readiness failed')

def deploy(data):
    tag='cloudforge:lab-'+uuid.uuid4().hex[:10]
    docker('build','-t',tag,'.')
    previous=data['releases'][-1] if data['releases'] else None
    port=8811 if not previous or previous['port']==8812 else 8812
    ident=docker('run','-d','--label',LABEL+'='+data['owner'],'-p',
                 f'127.0.0.1:{port}:8800',tag)
    try:
        healthy(ident)
    except Exception:
        docker('stop',ident)
        raise
    data['releases'].append(dict(id=ident,tag=tag,port=port))
    save(data)
    if previous:
        docker('stop',owned(data,previous))

def rollback(data):
    if len(data['releases'])<2:
        raise ValueError('Deploy twice before rollback')
    old,new=data['releases'][-2:]
    previous=owned(data,old)
    current=owned(data,new)
    docker('start',previous)
    try:
        healthy(previous)
    except Exception:
        docker('stop',previous)
        raise
    docker('stop',current)
    data.setdefault('retired',[]).append(data['releases'].pop())
    save(data)

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=['deploy','rollback','history','start','stop','logs','stats'])
    op=cli.parse_args().action
    data=json.loads(STATE.read_text()) if STATE.exists() else dict(owner=uuid.uuid4().hex,releases=[])
    if op=='history':
        print(json.dumps(data,indent=2))
        return
    if op=='deploy':
        deploy(data)
    elif op=='rollback':
        rollback(data)
    else:
        if not data['releases']:
            raise ValueError('Deploy the local demo first')
        ident=owned(data,data['releases'][-1])
        if op=='stats':
            subprocess.run(['docker','stats',ident],check=True)
            return
        if op=='logs':
            print(docker('logs','--tail','100',ident))
            return
        print(docker(op,ident))
    print('Selected release on port',data['releases'][-1]['port'])

if __name__=='__main__':
    main()
