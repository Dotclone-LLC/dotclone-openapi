# Dotclone OpenAPI spec

`openapi.yaml` describes the public Dotclone REST API (`https://api.dotclone.com/v1/...`),
50 operations. It is the source the SDKs are checked against.

- `endpoints.json`: the request parameters taken from the API reference sandbox
  (dotclone.com/pages/api-reference).
- `build_spec.py`: turns that into `openapi.yaml`, with the corrections found in
  the backend code (TTS `settings` object, extra methods, list response shapes).

```sh
pip install pyyaml openapi-spec-validator
python build_spec.py endpoints.json
python -c "from openapi_spec_validator import validate; import yaml; validate(yaml.safe_load(open('openapi.yaml')))"
```

Response bodies are only partly described (paged lists, TTS generate); the rest are
`object` for now.
