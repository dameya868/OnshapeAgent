import json
import sys
import math

INPUT_FILE = 'C:/Users/ameya/.claude/projects/C--Users-ameya-claude-cookbooks-claude-agent-sdk-onshape-agent/64f51b33-a5db-4ef3-9de0-bf0b7c77691c/tool-results/mcp-onshape_mcp-get_features-1776510288918.txt'

METERS_TO_MM = 1000.0

with open(INPUT_FILE, 'r') as fh:
    outer = json.load(fh)

text_data = outer[0]['text']
data = json.loads(text_data)

print("=" * 60)
print("TOP-LEVEL STRUCTURE")
print("=" * 60)
if isinstance(data, dict):
    for k, v in data.items():
        if isinstance(v, list):
            print(f"  {k}: list of {len(v)} items")
        else:
            print(f"  {k}: {type(v).__name__}")

features = data.get('features', [])
print(f"\nTotal features: {len(features)}")
for i, feat in enumerate(features):
    ftype = feat.get('type', '?')
    fname = feat.get('name', '?')
    bt = feat.get('btType', '?')
    print(f"  [{i}] type={ftype}, name={fname}, btType={bt}")

print("\n" + "=" * 60)
print("SEARCHING FOR SHEET METAL THICKNESS")
print("=" * 60)

def find_param(params, param_id):
    for p in params:
        if p.get('parameterId') == param_id:
            return p
    return None

def get_all_params(feature):
    """Recursively collect all parameters from a feature."""
    params = feature.get('parameters', [])
    result = list(params)
    for p in params:
        if 'parameters' in p:
            result.extend(p['parameters'])
    return result

for i, feat in enumerate(features):
    params = feat.get('parameters', [])
    fname = feat.get('name', '?')
    for p in params:
        pid = p.get('parameterId', '')
        if any(kw in pid.lower() for kw in ['thick', 'sheet', 'metal', 'gauge']):
            print(f"  Feature '{fname}' param '{pid}': {json.dumps(p, indent=2)[:500]}")
        if p.get('btType') == 'BTMParameterQuantity-145':
            expr = p.get('expression', '')
            if 'thick' in pid.lower() or 'thick' in expr.lower():
                print(f"  Feature '{fname}' param '{pid}': expression={expr}")

    if 'sheetMetal' in fname.lower() or 'sheet' in fname.lower():
        print(f"\n  Sheet metal feature found: '{fname}'")
        for p in params:
            print(f"    param: {p.get('parameterId', '?')} = {p.get('expression', p.get('value', '?'))}")

print("\n" + "=" * 60)
print("SEARCHING FOR ALL QUANTITY PARAMETERS (potential thickness)")
print("=" * 60)

for i, feat in enumerate(features):
    params = feat.get('parameters', [])
    fname = feat.get('name', '?')
    for p in params:
        if p.get('btType') == 'BTMParameterQuantity-145':
            pid = p.get('parameterId', '')
            expr = p.get('expression', '')
            val = p.get('value', None)
            print(f"  Feature '{fname}' [{pid}]: expression='{expr}', value={val}")

print("\n" + "=" * 60)
print("SEARCHING FOR SKETCHES WITH CIRCLES (HOLES)")
print("=" * 60)

for i, feat in enumerate(features):
    bt = feat.get('btType', '')
    fname = feat.get('name', '?')

    if 'Sketch' in bt or 'sketch' in fname.lower():
        entities = feat.get('entities', [])
        constraints = feat.get('constraints', [])

        print(f"\n  Sketch feature: '{fname}' (btType={bt})")
        print(f"    entities: {len(entities)}, constraints: {len(constraints)}")

        for e in entities:
            etype = e.get('btType', '')
            eid = e.get('entityId', '?')
            if 'Circle' in etype or 'Arc' in etype:
                params = e.get('parameters', [])
                print(f"    CIRCLE entity: {eid} (type={etype})")

                radius = None
                cx = cy = None

                if 'radius' in e:
                    radius = e['radius']
                if 'center' in e:
                    center = e['center']
                    cx = center.get('x', None)
                    cy = center.get('y', None)

                for p in params:
                    pid = p.get('parameterId', '')
                    if 'radius' in pid.lower():
                        radius = p.get('value', p.get('expression', None))
                    if 'center' in pid.lower():
                        pass

                print(f"      radius={radius}, center=({cx}, {cy})")
                print(f"      Full entity keys: {list(e.keys())}")
                print(f"      Full entity: {json.dumps(e, indent=2)[:800]}")

print("\n" + "=" * 60)
print("DUMP ALL SKETCH ENTITIES FOR INSPECTION")
print("=" * 60)

for i, feat in enumerate(features):
    bt = feat.get('btType', '')
    if 'Sketch' not in bt:
        continue
    fname = feat.get('name', '?')
    entities = feat.get('entities', [])

    print(f"\n  Sketch: '{fname}' has {len(entities)} entities")
    for j, e in enumerate(entities):
        etype = e.get('btType', '')
        eid = e.get('entityId', '?')
        print(f"    [{j}] btType={etype}, entityId={eid}")
        if 'Circle' in etype or 'circle' in etype.lower():
            print(f"         FULL: {json.dumps(e, indent=2)[:1000]}")
        elif 'Line' in etype or 'line' in etype.lower():
            print(f"         FULL: {json.dumps(e, indent=2)[:600]}")

print("\n" + "=" * 60)
print("DUMP ALL FEATURE TYPES FOR COMPLETENESS")
print("=" * 60)

for i, feat in enumerate(features):
    fname = feat.get('name', '?')
    bt = feat.get('btType', '?')
    ftype = feat.get('featureType', feat.get('type', '?'))
    params = feat.get('parameters', [])
    param_ids = [p.get('parameterId', '?') for p in params]
    print(f"  [{i}] '{fname}' btType={bt} featureType={ftype}")
    print(f"       paramIds: {param_ids}")
