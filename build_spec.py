"""Build openapi.yaml for the public Dotclone API.

Source: the API reference sandbox configs (endpoints.json, extracted from
dotclone.com/pages/api-reference) plus corrections checked against the backend
(emailAuth views). Run:  python build_spec.py endpoints.json
"""
import json, sys, copy
import yaml

SRC = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'endpoints.json', encoding='utf-8'))

TYPE = {'text': 'string', 'textarea': 'string', 'password': 'string', 'select': 'string', 'number': 'number',
        'slider': 'number', 'boolean': 'boolean', 'json': 'object', 'file': 'string'}
TAGS = {'agents': 'Agents', 'calls': 'Calls', 'campaigns': 'Campaigns', 'chats': 'Chats', 'phone-numbers': 'Phone numbers',
        'phone-providers': 'Phone numbers', 'tts': 'Text to speech', 'voices': 'Voices', 'agent': 'Voices'}

# operationId = sdk resource + method
OPS = {
 ('GET', '/v1/agents'): 'agents.list', ('POST', '/v1/agents'): 'agents.create',
 ('GET', '/v1/agents/{agent_id}'): 'agents.get', ('PUT', '/v1/agents/{agent_id}'): 'agents.update',
 ('DELETE', '/v1/agents/{agent_id}'): 'agents.delete', ('POST', '/v1/agents/{agent_id}/publish'): 'agents.publish',
 ('GET', '/v1/calls'): 'calls.list', ('POST', '/v1/calls/create'): 'calls.create', ('GET', '/v1/calls/stats'): 'calls.stats',
 ('GET', '/v1/calls/{call_id}'): 'calls.get', ('DELETE', '/v1/calls/{call_id}'): 'calls.delete',
 ('POST', '/v1/calls/{call_id}/end'): 'calls.end',
 ('GET', '/v1/calls/campaigns'): 'calls.campaigns.list', ('POST', '/v1/calls/campaigns'): 'calls.campaigns.create',
 ('GET', '/v1/calls/campaigns/{campaign_id}'): 'calls.campaigns.get', ('PUT', '/v1/calls/campaigns/{campaign_id}'): 'calls.campaigns.update',
 ('DELETE', '/v1/calls/campaigns/{campaign_id}'): 'calls.campaigns.delete',
 ('POST', '/v1/calls/campaigns/{campaign_id}/start'): 'calls.campaigns.start',
 ('POST', '/v1/calls/campaigns/{campaign_id}/pause'): 'calls.campaigns.pause',
 ('POST', '/v1/calls/campaigns/{campaign_id}/cancel'): 'calls.campaigns.cancel',
 ('GET', '/v1/chats'): 'chats.list', ('GET', '/v1/chats/stats'): 'chats.stats', ('POST', '/v1/chats/start'): 'chats.start',
 ('GET', '/v1/chats/{session_id}'): 'chats.get', ('POST', '/v1/chats/{session_id}/message'): 'chats.send_message',
 ('POST', '/v1/chats/{session_id}/end'): 'chats.end',
 ('GET', '/v1/phone-numbers'): 'phone_numbers.list', ('GET', '/v1/phone-numbers/{id}'): 'phone_numbers.get',
 ('PATCH', '/v1/phone-numbers/{id}'): 'phone_numbers.update', ('DELETE', '/v1/phone-numbers/{id}'): 'phone_numbers.delete',
 ('PUT', '/v1/phone-numbers/{id}/forwarding'): 'phone_numbers.set_forwarding',
 ('POST', '/v1/phone-numbers/sip-trunk'): 'phone_numbers.create_sip_trunk',
 ('GET', '/v1/phone-providers'): 'phone_providers.list', ('GET', '/v1/phone-providers/{provider}'): 'phone_providers.get',
 ('POST', '/v1/tts/generate'): 'tts.generate', ('POST', '/v1/tts/multi-voice'): 'tts.multi_voice',
 ('POST', '/v1/tts/preview'): 'tts.preview', ('POST', '/v1/tts/enhance'): 'tts.enhance',
 ('GET', '/v1/tts/status/{tts_id}'): 'tts.status', ('GET', '/v1/tts/voices'): 'tts.voices',
 ('GET', '/v1/tts/providers'): 'tts.providers', ('GET', '/v1/tts/model-settings/{model_id}'): 'tts.model_settings',
 ('GET', '/v1/tts/user-settings'): 'tts.user_settings',
 ('GET', '/v1/voices'): 'voices.list', ('POST', '/v1/voices/clone'): 'voices.clone',
 ('DELETE', '/v1/voices/{voice_id}'): 'voices.delete', ('POST', '/v1/agent/voices/preview'): 'voices.preview',
 ('GET', '/v1/agent/voices/clone-providers'): 'voices.clone_providers',
}

def prop(p):
    t = TYPE.get(p['type'], 'string')
    s = {'type': t}
    if p['type'] == 'json':
        s = {}  # object or array; documented in description
    if p['type'] == 'number' and isinstance(p.get('default'), int):
        s['type'] = 'integer'
    if p.get('description'): s['description'] = p['description']
    if p.get('default') not in (None, ''): s['default'] = p['default']
    opts = [o.get('value', o) if isinstance(o, dict) else o for o in (p.get('options') or [])]
    opts = [o for o in opts if o not in ('', None)]
    if opts and p['type'] == 'select' and p['name'] not in ('model', 'language'): s['enum'] = opts
    if p.get('min') is not None: s['minimum'] = p['min']
    if p.get('max') is not None: s['maximum'] = p['max']
    if p['type'] == 'file': s = {'type': 'array', 'items': {'type': 'string', 'format': 'binary'}, 'description': p.get('description', '')}
    if p['type'] == 'password': s['format'] = 'password'
    return s

paths = {}
for e in SRC:
    m, ep = e['method'].upper(), e['endpoint']
    op = {'operationId': OPS[(m, ep)], 'summary': e['title'], 'tags': [TAGS[ep.split('/')[2]]],
          'externalDocs': {'url': f"https://dotclone.com/pages/api-reference/{e['page']}.html"}}
    if ep.startswith('/v1/calls/campaigns'): op['tags'] = ['Campaigns']
    params = []
    for seg in [s[1:-1] for s in ep.split('/') if s.startswith('{')]:
        params.append({'name': seg, 'in': 'path', 'required': True, 'schema': {'type': 'string'}})
    for q in e.get('queryParams') or []:
        params.append({'name': q['name'], 'in': 'query', 'required': bool(q.get('required')), 'schema': prop(q)})
    if params: op['parameters'] = params
    body = e.get('bodyParams') or []
    if body:
        props = {b['name']: prop(b) for b in body}
        req = [b['name'] for b in body if b.get('required')]
        schema = {'type': 'object', 'properties': props}
        if req: schema['required'] = req
        ct = 'multipart/form-data' if e.get('contentType') == 'multipart/form-data' else 'application/json'
        op['requestBody'] = {'required': bool(req), 'content': {ct: {'schema': schema}}}
    op['responses'] = {'200': {'description': 'Success', 'content': {'application/json': {'schema': {'type': 'object'}}}},
                       'default': {'$ref': '#/components/responses/Error'}}
    paths.setdefault(ep, {})[m.lower()] = op

def P(ep, m): return paths[ep][m]
def body_props(ep, m): return P(ep, m)['requestBody']['content']['application/json']['schema']['properties']

# ---- corrections checked against the backend ----
# TTS voice settings are read from a `settings` object, not top-level fields.
for ep in ('/v1/tts/generate',):
    bp = body_props(ep, 'post')
    st = {k: bp.pop(k) for k in ('speed', 'stability', 'similarity_boost') if k in bp}
    bp['settings'] = {'type': 'object', 'description': 'Voice settings (provider specific)', 'properties': st}
    bp['noise_type'] = {'type': 'string', 'default': 'none', 'description': 'Background noise to mix in'}
    bp['noise_volume'] = {'type': 'number', 'default': 0.3, 'minimum': 0, 'maximum': 1}
body_props('/v1/tts/preview', 'post').update({'model': {'type': 'string'}, 'settings': {'type': 'object'}})
body_props('/v1/tts/multi-voice', 'post')['settings'] = {'type': 'object'}
P('/v1/tts/voices', 'get')['parameters'].append({'name': 'model', 'in': 'query', 'required': False, 'schema': {'type': 'string'}})
P('/v1/tts/generate', 'post')['responses']['200']['content']['application/json']['schema'] = {
    'type': 'object', 'properties': {'success': {'type': 'boolean'}, 'audio_url': {'type': 'string', 'format': 'uri'},
    'duration_estimate': {'type': 'number'}, 'credits_used': {'type': 'number'}, 'tts_id': {'type': 'integer'}}}
# Methods the backend has that the reference does not show yet
paths['/v1/tts/user-settings']['post'] = {'operationId': 'tts.update_user_settings', 'summary': 'Update TTS user settings', 'tags': ['Text to speech'],
    'requestBody': {'content': {'application/json': {'schema': {'type': 'object', 'properties': {k: {} for k in
        ['default_model', 'default_provider', 'noise_type', 'noise_volume', 'output_format', 'selected_model_option_id',
         'selected_voice_id', 'similarity_boost', 'speed', 'stability', 'style']}}}}},
    'responses': {'200': {'description': 'Success'}, 'default': {'$ref': '#/components/responses/Error'}}}
paths['/v1/phone-numbers/{id}/forwarding']['get'] = {'operationId': 'phone_numbers.get_forwarding', 'summary': 'Get call forwarding',
    'tags': ['Phone numbers'], 'parameters': [{'name': 'id', 'in': 'path', 'required': True, 'schema': {'type': 'string'}}],
    'responses': {'200': {'description': 'Success'}, 'default': {'$ref': '#/components/responses/Error'}}}
body_props('/v1/agents/{agent_id}/publish', 'post').update({'enable_incoming_calls': {'type': 'boolean'}, 'enable_sms': {'type': 'boolean'}})
body_props('/v1/calls/campaigns', 'post').update({'retry_interval_minutes': {'type': 'integer'}, 'retry_on_statuses': {'type': 'array', 'items': {'type': 'string'}}})
P('/v1/calls', 'get')['parameters'] += [{'name': n, 'in': 'query', 'required': False, 'schema': {'type': 'string'}} for n in ('agent_id', 'date_from', 'date_to')]
# Paged list responses
PAGED = {'type': 'object', 'properties': {'count': {'type': 'integer'}, 'page': {'type': 'integer'}, 'page_size': {'type': 'integer'},
         'total_pages': {'type': 'integer'}, 'results': {'type': 'array', 'items': {'type': 'object'}}}}
for ep in ('/v1/calls', '/v1/chats'):
    P(ep, 'get')['responses']['200']['content']['application/json']['schema'] = {'$ref': '#/components/schemas/PagedList'}
P('/v1/calls/campaigns', 'get')['responses']['200']['content']['application/json']['schema'] = {'type': 'object', 'properties': {
    'success': {'type': 'boolean'}, 'campaigns': {'type': 'array', 'items': {'type': 'object'}}, 'total': {'type': 'integer'}}}
P('/v1/agents', 'get')['responses']['200']['content']['application/json']['schema'] = {'type': 'array', 'items': {'type': 'object'}}

spec = {
 'openapi': '3.1.0',
 'info': {'title': 'Dotclone API', 'version': '1.0.0',
          'description': 'Public REST API for Dotclone AI voice and chat agents. Reference: https://dotclone.com/pages/api-reference/',
          'contact': {'email': 'support@dotclone.com'}},
 'servers': [{'url': 'https://api.dotclone.com'}],
 'security': [{'bearer': []}],
 'tags': [{'name': t} for t in dict.fromkeys(list(TAGS.values()) + ['Campaigns'])],
 'paths': dict(sorted(paths.items())),
 'components': {
   'securitySchemes': {'bearer': {'type': 'http', 'scheme': 'bearer', 'description': 'Secret API key (sk_live_...). Also accepted as the X-API-Key header.'}},
   'schemas': {'PagedList': PAGED, 'Error': {'type': 'object', 'description': 'One of these keys carries the message', 'properties': {
       'error': {'type': 'string'}, 'detail': {'type': 'string'}, 'message': {'type': 'string'}, 'success': {'type': 'boolean'}}}},
   'responses': {'Error': {'description': 'Error (400 bad request, 401 bad key, 402 not enough credit, 403, 404, 409, 429 rate limit with Retry-After, 5xx)',
       'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Error'}}}}}},
}
n = sum(len(v) for v in paths.values())
yaml.safe_dump(spec, open('openapi.yaml', 'w', encoding='utf-8'), sort_keys=False, allow_unicode=True, width=120)
print('operations:', n)
