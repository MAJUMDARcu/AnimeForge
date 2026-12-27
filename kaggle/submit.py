import json, os, re, subprocess as sp, sys, time, tempfile
from pathlib import Path

sha=os.environ['GITHUB_SHA']
run=os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
assert re.fullmatch('[a-f0-9]{40}',sha)
assert re.fullmatch('[0-9]+-[0-9]+',run)
slug='animeforge-gpu-38-majumdarcu'
def package(folder,user):
    assert re.fullmatch('[a-zA-Z0-9_-]+',user)
    ident=user+'/'+slug
    metadata=dict(id=ident,title='AnimeForge GPU 38 MAJUMDARcu',code_file='render.py',
                  language='python',kernel_type='script',is_private=True,enable_gpu=True,
                  enable_internet=True,dataset_sources=[],competition_sources=[],kernel_sources=[])
    (folder/'kernel-metadata.json').write_text(json.dumps(metadata))
    code=Path('kaggle/worker.py').read_text().replace('COMMIT_ID',sha).replace('RUN_ID',run)
    compile(code,'render.py','exec')
    (folder/'render.py').write_text(code)
    return ident

def fresh(result):
    return result.get('run')==run and result.get('sha')==sha and bool(result.get('gpu'))

def verify(folder):
    assert fresh(json.loads((folder/'render.json').read_text())), 'Rejected stale output'
    movie=str(folder/'AnimeForge38.mp4')
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',movie]))['streams']
    assert int(v['nb_frames'])==2280 and v['avg_frame_rate']=='60/1' and a['channels']==2
    assert all(abs(float(s['duration'])-38)<.03 for s in (v,a))
    sp.run(['ffmpeg','-v','error','-xerror','-i',movie,'-map','0','-f','null','-'],check=True)
    print('Verified 38 seconds at 60 fps with stereo audio')

def cli(*args):
    return sp.check_output(['kaggle','kernels',*args],text=True,timeout=200)

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        if '--test' in sys.argv:
            package(folder,'example')
            meta=json.loads((folder/'kernel-metadata.json').read_text())
            assert meta['enable_gpu'] and meta['is_private']
            assert not fresh(dict(run='old',sha=sha,gpu='test'))
            assert not fresh(dict(run=run,sha=sha,gpu=''))
            (folder/'render.json').write_text(json.dumps(dict(run=run,sha=sha,gpu='fixture')))
            sp.run(['ffmpeg','-v','error','-f','lavfi','-i','color=size=64x64:rate=60','-f','lavfi','-i','anullsrc=cl=stereo:r=48000','-t','38','-c:v','libx264','-c:a','aac',str(folder/'AnimeForge38.mp4')],check=True)
            verify(folder)
            print('Synthetic media test passed. No GPU requested by test.')
            return
        user=os.getenv('KAGGLE_USERNAME')
        if not user or not os.getenv('KAGGLE_API_TOKEN'):
            print('::warning::Kaggle GPU not submitted. Set KAGGLE_USERNAME and KAGGLE_API_TOKEN.')
            sys.exit(1)
        ident=package(folder,user)
        try:
            response=cli('push','-p',tmp,'--accelerator','NvidiaTeslaT4')
        except sp.CalledProcessError:
            sys.exit('Kaggle rejected the submission. Review the CLI message above. No GPU result claimed.')
        if 'error' in response.lower():raise RuntimeError('Kaggle rejected submission')
        print('Requested Kaggle T4')
        for _ in range(180):
            time.sleep(30)
            status=cli('status',ident).lower()
            if any(x in status for x in ('cancel','error','fail')):raise RuntimeError('Kaggle job failed. Check the private kernel log.')
            if 'complete' in status:
                cli('output',ident,'-p','result','--file-pattern',r'^(AnimeForge38\.mp4|review\.jpg|render\.json)$')
                verify(Path('result'))
                with open(os.environ['GITHUB_OUTPUT'],'a') as out:print('verified=yes',file=out)
                return
        raise TimeoutError('Kaggle did not complete in 90 minutes')
main()
