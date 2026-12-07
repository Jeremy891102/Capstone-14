"""Run in the original Azure environment; reads only, emits JSON to stdout."""
import ast
import base64
import copy
import hashlib
import importlib.metadata
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path('/home/azureuser/Capstone-14')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    packages = {}
    for name in ['httpx', 'httpcore', 'google-genai', 'video-report']:
        try:
            d = importlib.metadata.distribution(name)
            packages[name] = {'version': d.version, 'metadata_path': str(d._path),
                              'metadata_mtime_unix': d._path.stat().st_mtime}
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    result = {'python': sys.version, 'executable': sys.executable, 'platform': platform.platform(),
              'packages': packages, 'media': [], 'calls': [], 'files': [], 'writes_to_original': False}
    media = {}
    import httpx
    ffmpeg = ROOT / '.venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2'
    assert ffmpeg.is_file(), 'Preserved bundled ffmpeg unavailable; do not install a replacement'
    for k in [8, 32]:
        run = ROOT / f'outputs/vertex_argon_full_size{k}_20261028'
        source = run / 'inputs/requests.jsonl'
        code = run / 'full.py'
        for p in [source, code, run / 'pilot_adapter.py', run / 'plan.json', run / 'per_call.csv', run / 'per_field.csv']:
            result['files'].append({'path': str(p), 'sha256': sha(p.read_bytes()), 'mtime_unix': p.stat().st_mtime})
        tree = ast.parse(code.read_text())
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'snapshot_for')
        ns = {}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), str(code), 'exec'), ns)
        for row in map(json.loads, source.read_text().splitlines()):
            clip = row['canonical_clip']
            path = Path(clip['clip_path'])
            if path not in media:
                data = path.read_bytes()
                assert len(data) == clip['clip_bytes'] and sha(data) == clip['clip_sha256']
                # Match the project's existing metadata-inspection method. No output file,
                # transcoding, package install or modification of the source media.
                probe = subprocess.run([str(ffmpeg), '-nostdin', '-i', str(path)], capture_output=True, text=True)
                video = re.findall(r'Stream[^\n]*Video:[^\n]*?,\s*(\d+)x(\d+)(?=[, ])[^\n]*? (\d+(?:\.\d+)?) fps', probe.stderr)
                audio = re.findall(r'Stream[^\n]*Audio:', probe.stderr)
                duration = re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)', probe.stderr)
                assert probe.returncode == 1 and 'At least one output file must be specified' in probe.stderr
                assert len(video) == 1 and not audio and duration
                width, height, fps = video[0]
                assert int(height) == 480 and float(fps) == 2
                duration_s = int(duration[1]) * 3600 + int(duration[2]) * 60 + float(duration[3])
                media[path] = {'report_id': row['request']['report_id'], 'path': str(path), 'sha256': sha(data), 'bytes': len(data),
                               'width': int(width), 'height': int(height), 'fps': float(fps), 'duration_s': duration_s,
                               'audio_streams': len(audio), 'mtime_unix': path.stat().st_mtime,
                               'inspection_tool': str(ffmpeg), 'inspection_stderr': probe.stderr}
            else:
                data = path.read_bytes()
                assert sha(data) == clip['clip_sha256']
            snap = ns['snapshot_for'](row)
            body = copy.deepcopy(snap)
            body['contents'][0]['parts'][1]['inlineData'] = {'mimeType': 'video/mp4', 'data': base64.b64encode(data).decode()}
            # This is the same public request builder as the historical client.post(json=body).
            # No send(), transport, client, credentials, or model invocation.
            request = httpx.Request('POST', 'https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent', json=body)
            result['calls'].append({'k': k, 'call_id': row['request']['call_id'], 'report_id': row['request']['report_id'],
                                    'snapshot_sha256': sha(json.dumps(snap, sort_keys=True).encode()),
                                    'reconstructed_wire_sha256': sha(request.content), 'wire_bytes': len(request.content),
                                    'hash_basis': 'Reconstructed from original media, snapshot_for and currently preserved original Azure httpx; not a captured historical packet.'})
    result['media'] = list(media.values())
    assert len(result['media']) == 73 and len(result['calls']) == 365
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
