"""正常Waitress/Vite服务、真实Edge、停止后同库重启，服务仅限本批副本。"""
from batch import *
sys.path.insert(0,str(ROOT/'scripts'))
from verify_runtime import server,free_port,wait_url

def verify(source,python,label,database,modes,lifecycle):
    source=safe(source);database=safe(database);(source/'.analysis').mkdir(exist_ok=True)
    records=[]
    for mode in modes:
        port=free_port();pids=[]
        env=clean_env();env['DATABASE_PATH']=str(database)
        before=OUT/(label+'-'+mode+'-before.json')
        run(label+'-'+mode+'-fingerprint-before',[python,'-B',OUT/'system_worker.py','fingerprint',database,before],source)
        for cycle in ['start','restart']:
            local=OUT/(label+'-'+mode+'-'+cycle);local.mkdir()
            command=[str(python),'-B','backend/manage.py','serve','--mode',mode,'--port',str(port)]
            metadata=dict(mode=mode,cycle=cycle,source=str(source),database=str(database),command=command,started_at=now())
            save(local/'service.json',metadata)
            with server(command,source,env,local/'backend.log') as process:
                pids.append(process.pid);metadata['backend_pid']=process.pid
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    vite=[shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)]
                    metadata.update(vite_command=vite,vite_port=vite_port)
                    with server(vite,source,env,local/'vite.log') as vp:
                        metadata['vite_pid']=vp.pid;base=f'http://127.0.0.1:{vite_port}';wait_url(base)
                        run(local.name+'-edge',[shutil.which('node'),OUT/'system_edge.mjs',base,local,source,lifecycle],source,env)
                    metadata['vite_stopped']=vp.poll() is not None
                else:run(local.name+'-edge',[shutil.which('node'),OUT/'system_edge.mjs',base,local,source,lifecycle],source,env)
            metadata.update(finished_at=now(),backend_stopped=process.poll() is not None)
            save(local/'service.json',metadata)
            after=OUT/(label+'-'+mode+'-'+cycle+'-after.json')
            run(local.name+'-fingerprint-after',[python,'-B',OUT/'system_worker.py','fingerprint',database,after],source)
            assert json.loads(before.read_text(encoding='utf-8'))==json.loads(after.read_text(encoding='utf-8'))
            records.append(metadata|dict(full_database_persistent=True,edge=json.loads((local/'result.json').read_text(encoding='utf-8'))))
        assert pids[0]!=pids[1]
    save(OUT/(label+'-results.json'),dict(passed=True,records=records,real_mail_attempts=0,personal_material_used=False,independent_review=False,human_acceptance=None))

if __name__=='__main__':
    verify(SCRATCH/'restore-source',Path(sys.executable),'restore-runtime',SCRATCH/'restore-source-restored.sqlite3',['demo'],OUT/'restore-lifecycle.json')
    print('Restored database actual Waitress/Edge/restart passed.')
