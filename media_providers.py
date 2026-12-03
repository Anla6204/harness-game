"""Small direct media adapters. No OhMyGame runtime; Python standard library only.

Provider separation and task-resume design informed by WhiteTowerAI/ohmygame.
See THIRD_PARTY_NOTICES.md. All paid POSTs are single-attempt operations.
"""
import base64
import json
import os
from pathlib import Path
import struct
import urllib.error
import urllib.parse
import urllib.request
import uuid

MAX_BYTES = 100 * 1024 * 1024
PROVIDERS = {
    'openai': {'env': 'OPENAI_API_KEY', 'base': 'https://api.openai.com/v1',
               'operations': ['image.generate', 'image.edit']},
    'tripo': {'env': 'TRIPO_API_KEY', 'base': 'https://openapi.tripo3d.ai/v3',
              'operations': ['model3d.text', 'model3d.image']},
    'elevenlabs': {'env': 'ELEVENLABS_API_KEY', 'base': 'https://api.elevenlabs.io',
                   'operations': ['audio.sfx', 'audio.speech', 'audio.music']},
    'external': {'operations': ['image.generate', 'image.edit', 'model3d.text',
                                'model3d.image', 'audio.sfx', 'audio.speech', 'audio.music']},
}
PARAMS = {
    'image.generate': {'size', 'quality', 'background'},
    'image.edit': {'size', 'quality', 'background'},
    'model3d.text': {'face_limit', 'texture', 'pbr'},
    'model3d.image': {'face_limit', 'texture', 'pbr'},
    'audio.sfx': {'duration_seconds', 'loop', 'prompt_influence'},
    'audio.speech': {'voice_id', 'language_code'},
    'audio.music': {'duration_seconds', 'instrumental'},
}


class ProviderError(ValueError):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward credentials or repeat a paid POST after a redirect.
        raise ProviderError('Redirect refused; verify the provider endpoint.')


def request(url, *, method='GET', headers=None, payload=None, raw=None, timeout=60):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
        raise ProviderError('Expected an HTTPS provider/artifact URL without credentials.')
    headers = dict(headers or {})
    if payload is not None:
        raw = json.dumps(payload, allow_nan=False).encode()
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=raw, method=method, headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=timeout) as response:
            data = response.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ProviderError('Response exceeds 100 MiB.')
            return data, dict(response.headers)
    except urllib.error.HTTPError as error:
        # Provider error bodies/URLs can contain prompts, signed URLs or credentials.
        raise ProviderError(f'Provider HTTP {error.code}; inspect account access/quota. No automatic retry.') from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderError('Network failure; submission may have reached provider. Do not resubmit blindly.') from None


def decode(data):
    try:
        value = json.loads(data)
        if not isinstance(value, dict):
            raise ValueError()
        return value
    except (ValueError, TypeError):
        raise ProviderError('Invalid provider JSON response.') from None


def tripo_data(data):
    value = decode(data)
    if value.get('code') != 0 or not isinstance(value.get('data'), dict):
        raise ProviderError('Tripo rejected the request; inspect the provider dashboard.')
    return value['data']


def multipart(fields, files):
    boundary = 'harness' + uuid.uuid4().hex
    pieces = []
    for name, value in fields.items():
        pieces.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    for index, (field, path) in enumerate(files):
        data = Path(path).read_bytes()
        suffix = Path(path).suffix.lower()
        mime = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}[suffix]
        pieces.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="reference-{index}{suffix}"\r\nContent-Type: {mime}\r\n\r\n'.encode(), data, b'\r\n'])
    pieces.append(f'--{boundary}--\r\n'.encode())
    return b''.join(pieces), {'Content-Type': f'multipart/form-data; boundary={boundary}'}


def credentials(provider):
    env = PROVIDERS[provider]['env']
    key = os.environ.get(env, '').strip()
    if not key:
        raise ProviderError(f'Missing {env}. Configure it in the process running the agent/CLI.')
    return {'xi-api-key': key} if provider == 'elevenlabs' else {'Authorization': 'Bearer ' + key}


def validate_options(recipe):
    provider, op, params = recipe['provider'], recipe['operation'], recipe['params']
    if provider not in PROVIDERS or op not in PROVIDERS[provider]['operations']:
        raise ValueError('Unsupported provider/operation; use a configured external tool if needed.')
    if set(params) - PARAMS[op]:
        raise ValueError('Unsupported parameters: ' + ', '.join(sorted(set(params) - PARAMS[op])))
    for field in ('texture', 'pbr', 'loop', 'instrumental'):
        if field in params and not isinstance(params[field], bool):
            raise ValueError(field + ' must be boolean.')
    if params.get('pbr') and params.get('texture') is False:
        raise ValueError('PBR requires textures.')
    if 'face_limit' in params and (type(params['face_limit']) is not int or not 48 <= params['face_limit'] <= 2_000_000):
        raise ValueError('Invalid face_limit. Also check limits of the selected model.')
    duration = params.get('duration_seconds')
    if duration is not None:
        low, high = (0.5, 30) if op == 'audio.sfx' else (3, 600)
        if type(duration) not in (int, float) or not low <= duration <= high:
            raise ValueError(f'duration_seconds must be {low}..{high}.')
    if op == 'audio.speech' and not isinstance(params.get('voice_id'), str):
        raise ValueError('audio.speech needs a provider voice_id.')
    if op == 'audio.speech' and not params['voice_id'].strip():
        raise ValueError('voice_id cannot be empty.')
    if 'prompt_influence' in params and (type(params['prompt_influence']) not in (int, float) or not 0 <= params['prompt_influence'] <= 1):
        raise ValueError('prompt_influence must be 0..1.')
    if 'language_code' in params and (not isinstance(params['language_code'], str) or not params['language_code'].strip()):
        raise ValueError('language_code must be a nonempty string.')
    if op.startswith('image.'):
        for field in ('size', 'quality', 'background'):
            if field in params and not isinstance(params[field], str):
                raise ValueError(field + ' must be a string.')
    count = len(recipe['references'])
    if provider != 'external' and op == 'model3d.image' and count != 1:
        raise ValueError('This adapter needs exactly one image; use external for multiview.')
    if provider == 'external' and op == 'model3d.image' and not 1 <= count <= 16:
        raise ValueError('External image-to-3D requires 1..16 references; verify the actual tool limit.')
    if op == 'image.edit' and not 1 <= count <= 16:
        raise ValueError('image.edit needs 1..16 reference images.')
    if op not in ('model3d.image', 'image.edit') and count:
        raise ValueError('This operation cannot consume reference images; use image.edit/model3d.image.')
    if provider == 'tripo' and op == 'model3d.text' and len(recipe['prompt']) > 1024:
        raise ValueError('Tripo text prompt must be at most 1024 characters.')


def submit(recipe, root, transport=request, checkpoint=lambda **fields: None):
    """Return bytes for sync APIs or persist/return a remote task for async APIs."""
    provider, op = recipe['provider'], recipe['operation']
    base = PROVIDERS[provider]['base']
    auth = credentials(provider)
    params = recipe['params']
    references = [root / item['path'] for item in recipe['references']]
    if provider == 'openai':
        body = {'model': recipe['model'], 'prompt': recipe['prompt'], 'n': 1, 'output_format': 'png', **params}
        if op == 'image.edit':
            raw, headers = multipart(body, [('image[]', path) for path in references])
            data, headers = transport(base + '/images/edits', method='POST', headers={**auth, **headers}, raw=raw, timeout=600)
        else:
            data, headers = transport(base + '/images/generations', method='POST', headers=auth, payload=body, timeout=600)
        value = decode(data)
        try:
            output = base64.b64decode(value['data'][0]['b64_json'], validate=True)
        except (KeyError, IndexError, TypeError, ValueError):
            raise ProviderError('Expected GPT Image base64 output; this adapter does not support URL-only image models.') from None
        return {'bytes': output, 'extension': '.png', 'usage': value.get('usage'),
                'remote_id': headers.get('x-request-id') or headers.get('X-Request-Id')}
    if provider == 'tripo':
        body = {'model': recipe['model'], **params}
        if op == 'model3d.image':
            raw, headers = multipart({}, [('file', references[0])])
            data, _ = transport(base + '/files', method='POST', headers={**auth, **headers}, raw=raw)
            token = tripo_data(data).get('file_token')
            if not isinstance(token, str) or not token:
                raise ProviderError('Tripo returned no upload token.')
            checkpoint(upload_token=token)
            body['input'] = token
        else:
            body['prompt'] = recipe['prompt']
        endpoint = '/generation/image-to-model' if references else '/generation/text-to-model'
        data, _ = transport(base + endpoint, method='POST', headers=auth, payload=body)
        task_id = tripo_data(data).get('task_id')
        if not isinstance(task_id, str) or not task_id:
            raise ProviderError('Tripo returned no task ID; reconcile in provider dashboard.')
        checkpoint(remote_id=task_id)
        return {'remote_id': task_id}
    body = {'model_id': recipe['model']}
    if op == 'audio.sfx':
        endpoint = '/v1/sound-generation'
        body.update(text=recipe['prompt'], **params)
    elif op == 'audio.speech':
        endpoint = '/v1/text-to-speech/' + urllib.parse.quote(params['voice_id'], safe='')
        body.update(text=recipe['prompt'])
        if params.get('language_code'):
            body['language_code'] = params['language_code']
    else:
        endpoint = '/v1/music'
        body.update(prompt=recipe['prompt'])
        if 'duration_seconds' in params:
            body['music_length_ms'] = round(params['duration_seconds'] * 1000)
        if 'instrumental' in params:
            body['force_instrumental'] = params['instrumental']
    data, headers = transport(base + endpoint + '?output_format=mp3_44100_128', method='POST', headers=auth, payload=body, timeout=600)
    return {'bytes': data, 'extension': '.mp3', 'remote_id': headers.get('request-id') or headers.get('Request-Id')}


def poll(provider, remote_id, transport=request):
    if provider != 'tripo':
        raise ValueError('Only the Tripo adapter supports remote polling. Sync jobs need dashboard reconciliation.')
    url = PROVIDERS['tripo']['base'] + '/tasks/' + urllib.parse.quote(remote_id, safe='')
    data, _ = transport(url, headers=credentials('tripo'))
    task = tripo_data(data)
    status = task.get('status')
    if status in ('queued', 'running'):
        return {'status': status}
    if status in ('failed', 'cancelled', 'canceled', 'banned', 'expired'):
        return {'status': 'failed'}
    if status != 'success':
        raise ProviderError('Unknown Tripo task status; keep the existing task ID.')
    url = task.get('output', {}).get('model_url')
    if not isinstance(url, str):
        raise ProviderError('Completed task has no model URL; check expiration in dashboard.')
    # Download without authentication headers; signed URLs are never persisted.
    data, _ = transport(url)
    return {'status': 'generated', 'bytes': data, 'extension': '.glb',
            'usage': {key: task[key] for key in ('credits_consumed', 'cost_amount', 'currency') if key in task}}


def validate_artifact(data, extension):
    """Cheap format checks, NOT decoding, geometry review or listening tests."""
    if not data or len(data) > MAX_BYTES:
        raise ValueError('Empty or oversized media artifact.')
    good = False
    if extension == '.png':
        good = len(data) >= 33 and data[:8] == b'\x89PNG\r\n\x1a\n' and data[12:16] == b'IHDR'
    elif extension in ('.jpg', '.jpeg'):
        good = data[:3] == b'\xff\xd8\xff' and data[-2:] == b'\xff\xd9'
    elif extension == '.webp':
        good = data[:4] == b'RIFF' and data[8:12] == b'WEBP'
    elif extension == '.glb':
        good = len(data) >= 20 and data[:4] == b'glTF' and struct.unpack('<II', data[4:12]) == (2, len(data))
    elif extension == '.mp3':
        good = len(data) > 10 and (data[:3] == b'ID3' or data[0] == 255 and data[1] & 224 == 224)
    elif extension == '.wav':
        good = len(data) >= 44 and data[:4] == b'RIFF' and data[8:12] == b'WAVE'
    elif extension == '.ogg':
        good = len(data) > 27 and data[:4] == b'OggS'
    if not good:
        raise ValueError('Artifact signature/size does not match supported format: ' + extension)


def doctor(probe=False, transport=request):
    result = {}
    endpoints = {'openai': '/models', 'tripo': '/account/balance', 'elevenlabs': '/v2/voices?page_size=1'}
    for name, definition in PROVIDERS.items():
        if name == 'external':
            result[name] = {'status': 'client tool discovery required'}
            continue
        configured = bool(os.environ.get(definition['env'], '').strip())
        entry = {'env': definition['env'], 'configured': configured, 'status': 'unverified', 'operations': definition['operations']}
        if probe and configured:
            try:
                data, _ = transport(definition['base'] + endpoints[name], headers=credentials(name))
                tripo_data(data) if name == 'tripo' else decode(data)
                entry['status'] = 'authentication probe passed; generation/model access unverified'
            except ProviderError as error:
                entry['status'] = str(error)
        result[name] = entry
    return result
