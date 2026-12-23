"""Executable protocol contract checks, not a runtime server implementation."""
import json
import sys
from pathlib import Path
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parents[1]
protocol = ROOT / 'protocol'
path = protocol / 'openapi.yaml'
spec = json.loads('\n'.join(path.read_text().splitlines()[1:]))
validate(spec, base_uri=path.as_uri())
schema = json.loads((protocol / 'events.schema.json').read_text())
Draft202012Validator.check_schema(schema)
validators = {'event': Draft202012Validator(schema)}
for name in schema['$defs']:
    validators[name] = Draft202012Validator({'$defs': schema['$defs'], '$ref': '#/$defs/' + name})
# Catch accidental removal of authentication from ordinary endpoints.
assert spec['security'] == [{'phoneToken': []}]
for route, methods in spec['paths'].items():
    for method, operation in methods.items():
        if method not in ('get', 'post', 'put', 'delete'):
            continue
        if route not in ('/v1/info', '/v1/pair'):
            assert operation.get('security', spec['security']) == [{'phoneToken': []}]
for route in ('/v1/rows', '/v1/hidden'):
    assert any(p['name'] == 'If-Match' and p['required'] for p in spec['paths'][route]['put']['parameters'])
cases = json.loads((protocol / 'fixtures/messages.json').read_text())
assert len({c['name'] for c in cases}) == len(cases)
positive = negative = 0
for case in cases:
    value = case['value']
    valid = validators[case['schema']].is_valid(value)
    # Cross-field invariants JSON Schema cannot express directly; fixtures will
    # also run against the real Java dispatcher once that exists.
    if valid and case['schema'] == 'Rows':
        packages = [p for row in value['rows'] for p in row['packages']]
        valid = len(packages) == len(set(packages))
    if valid and case['schema'] == 'event' and value['type'] in ('action', 'ack'):
        valid = value['id'] == value['payload']['id']
    assert valid == case['valid'], case['name']
    if valid:
        positive += 1
    else:
        negative += 1
assert positive > 0 and negative > 0
print(f'PASS: OpenAPI, schema, auth/revision guards, {positive} positive and {negative} negative fixtures')

# Validate actual host TLS/WSS producer output when the Java gate has run.
for filename in ('state.json','ack.json'):
    actual=ROOT/'launcher/build/lan-check/events'/filename
    if actual.exists():
        validators['event'].validate(json.loads(actual.read_text()))
print('PASS: available actual WSS state/ACK output matches the event schema')

# This is mandatory: no green schema gate based only on hand-written fixtures or
# a stale export from a prior transport build. Run check-contract.sh first.
sys.path.insert(0, str(protocol))
from contract_support import producer_digest
exports = ROOT/'launcher/build/contract-check/responses'
assert (exports/'manifest.json').is_file(), 'Missing real HTTP exports: run sh tests/check-contract.sh after check-lan.sh'
assert (exports/'producer.sha256').read_text().strip() == producer_digest(ROOT), 'HTTP exports are stale: rerun tests/check-contract.sh'
actual_cases = json.loads((exports/'manifest.json').read_text())
assert len(actual_cases) >= 30
assert len({case['file'] for case in actual_cases}) == len(actual_cases)
covered = set()
for case in actual_cases:
    operation = spec['paths'][case['route']][case['method']]
    response = operation['responses'].get(case['status'], operation['responses'].get('default'))
    reference = response['content']['application/json']['schema']['$ref']
    assert reference.startswith('./events.schema.json#/$defs/')
    response_schema = reference.rsplit('/', 1)[1]
    output = exports/case['file']
    assert output.parent == exports and output.suffix == '.json' and output.stat().st_size <= 16384
    value = json.loads(output.read_text())
    validators[response_schema].validate(value)
    if response_schema == 'Rows':
        packages = [p for row in value['rows'] for p in row['packages']]
        assert len(packages) == len(set(packages))
    assert not any(key in value for key in ('token','key','owner','authorization'))
    covered.add((case['route'], case['method'], case['status']))
required = {
 ('/v1/rows','get','200'),('/v1/rows','put','200'),('/v1/rows','put','409'),
 ('/v1/hidden','get','200'),('/v1/hidden','put','200'),('/v1/hidden','put','409'),
 ('/v1/hidden/apps','get','200'),('/v1/status','get','200'),('/v1/status','get','401'),
 ('/v1/artwork/{package}/{kind}','put','200'),('/v1/artwork/{package}/{kind}','put','400'),
 ('/v1/artwork/{package}/{kind}','delete','200'),
 ('/v1/artwork/{package}/{kind}/commit','post','200'),('/v1/artwork/{package}/{kind}/commit','post','400'),
 ('/v1/artwork/{package}/{kind}/cancel','post','200'),
 ('/v1/provider/enable','post','200'),('/v1/provider/enable','post','401'),
 ('/v1/provider/disable','post','200'),('/v1/provider/refresh','get','200'),
 ('/v1/provider/refresh/{package}','post','200'),('/v1/provider/refresh/{package}','post','409'),
 ('/v1/provider/refresh/{package}/{transition}','post','200'),('/v1/provider/refresh/{package}/{transition}','post','409'),
}
assert required <= covered, 'Missing required real HTTP response coverage'
assert '/v1/actions' not in spec['paths'], 'There is no HTTP actions endpoint'
assert '101' in spec['paths']['/v1/events']['get']['responses']
for route in ('/v1/provider/enable','/v1/provider/disable','/v1/provider/refresh/{package}', '/v1/provider/refresh/{package}/{transition}'):
    assert 'requestBody' not in spec['paths'][route]['post'], 'Provider secrets/bodies must never be accepted'
assert 'requestBody' not in spec['paths']['/v1/provider/refresh']['get']
assert spec['paths']['/v1/artwork/{package}/{kind}']['put']['x-max-body-bytes'] == 2097152
print(f'PASS: {len(actual_cases)} fresh real TLS HTTP responses validate against implemented route schemas')
