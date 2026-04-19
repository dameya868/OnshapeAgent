const fs = require('fs');

const INPUT_FILE = 'C:/Users/ameya/.claude/projects/C--Users-ameya-claude-cookbooks-claude-agent-sdk-onshape-agent/64f51b33-a5db-4ef3-9de0-bf0b7c77691c/tool-results/mcp-onshape_mcp-get_features-1776510288918.txt';

const raw = fs.readFileSync(INPUT_FILE, 'utf-8');
const outer = JSON.parse(raw);
const data = JSON.parse(outer[0].text);

const METERS_TO_MM = 1000.0;

console.log("============================================================");
console.log("TOP-LEVEL STRUCTURE");
console.log("============================================================");
for (const [k, v] of Object.entries(data)) {
    if (Array.isArray(v)) {
        console.log(`  ${k}: array of ${v.length} items`);
    } else {
        console.log(`  ${k}: ${typeof v}`);
    }
}

const features = data.features || [];
console.log(`\nTotal features: ${features.length}`);
for (let i = 0; i < features.length; i++) {
    const f = features[i];
    console.log(`  [${i}] name="${f.name || '?'}" btType=${f.btType || '?'} featureType=${f.featureType || '?'}`);
}

console.log("\n============================================================");
console.log("SHEET METAL THICKNESS SEARCH");
console.log("============================================================");

for (const feat of features) {
    const params = feat.parameters || [];
    const fname = feat.name || '?';
    for (const p of params) {
        const pid = p.parameterId || '';
        const pidLower = pid.toLowerCase();
        if (pidLower.includes('thick') || pidLower.includes('sheet') || pidLower.includes('gauge')) {
            console.log(`  Feature '${fname}' param '${pid}':`);
            console.log(`    expression=${p.expression}, value=${p.value}, btType=${p.btType}`);
        }
    }
    const fnameLower = fname.toLowerCase();
    if (fnameLower.includes('sheet') || fnameLower.includes('metal')) {
        console.log(`\n  ** Sheet metal feature: '${fname}' **`);
        for (const p of params) {
            console.log(`    ${p.parameterId}: expression="${p.expression || ''}" value=${p.value !== undefined ? p.value : 'N/A'} btType=${p.btType}`);
        }
    }
}

console.log("\n============================================================");
console.log("ALL QUANTITY PARAMETERS");
console.log("============================================================");

for (const feat of features) {
    const params = feat.parameters || [];
    const fname = feat.name || '?';
    for (const p of params) {
        if (p.btType === 'BTMParameterQuantity-145') {
            const pid = p.parameterId || '';
            console.log(`  Feature '${fname}' [${pid}]: expression='${p.expression}' value=${p.value}`);
            if (p.value !== undefined && p.value !== null) {
                console.log(`    -> in mm: ${p.value * METERS_TO_MM}`);
            }
        }
    }
}

console.log("\n============================================================");
console.log("SKETCH ENTITIES (looking for circles/holes and rectangles)");
console.log("============================================================");

for (const feat of features) {
    const bt = feat.btType || '';
    if (!bt.includes('Sketch')) continue;
    const fname = feat.name || '?';
    const entities = feat.entities || [];
    const constraints = feat.constraints || [];

    console.log(`\n  Sketch: '${fname}' - ${entities.length} entities, ${constraints.length} constraints`);

    for (let j = 0; j < entities.length; j++) {
        const e = entities[j];
        const etype = e.btType || '';
        const eid = e.entityId || '?';
        console.log(`    [${j}] btType=${etype} entityId=${eid}`);

        if (etype.includes('Circle') || etype.includes('circle')) {
            const radius = e.radius;
            const cx = e.center ? e.center.x : undefined;
            const cy = e.center ? e.center.y : undefined;
            console.log(`      ** CIRCLE: radius=${radius} (${radius !== undefined ? radius * METERS_TO_MM : '?'} mm), center=(${cx !== undefined ? cx * METERS_TO_MM : '?'}, ${cy !== undefined ? cy * METERS_TO_MM : '?'}) mm`);
            console.log(`      Full keys: ${Object.keys(e).join(', ')}`);
            if (e.parameters) {
                for (const p of e.parameters) {
                    console.log(`        param: ${p.parameterId} = ${p.expression || p.value}`);
                }
            }
        }

        if (etype.includes('Line') || etype.includes('line')) {
            const sx = e.startPoint ? e.startPoint.x : (e.startParam ? e.startParam : undefined);
            const sy = e.startPoint ? e.startPoint.y : undefined;
            const ex2 = e.endPoint ? e.endPoint.x : (e.endParam ? e.endParam : undefined);
            const ey = e.endPoint ? e.endPoint.y : undefined;
            console.log(`      LINE: start=(${sx}, ${sy}) end=(${ex2}, ${ey})`);
            console.log(`      Full keys: ${Object.keys(e).join(', ')}`);
            const snippet = JSON.stringify(e).substring(0, 500);
            console.log(`      Data: ${snippet}`);
        }
    }
}

console.log("\n============================================================");
console.log("LOOKING AT EXTRUDE FEATURES FOR DIMENSIONS");
console.log("============================================================");

for (const feat of features) {
    const ftype = feat.featureType || '';
    const fname = feat.name || '?';
    if (ftype.includes('extrude') || ftype.includes('Extrude') || fname.toLowerCase().includes('extrude')) {
        console.log(`\n  Extrude: '${fname}' featureType=${ftype}`);
        const params = feat.parameters || [];
        for (const p of params) {
            console.log(`    ${p.parameterId}: expression="${p.expression || ''}" value=${p.value !== undefined ? p.value : 'N/A'} btType=${p.btType}`);
        }
    }
}

console.log("\n============================================================");
console.log("RAW DUMP OF FIRST FEW FEATURES (truncated)");
console.log("============================================================");

for (let i = 0; i < Math.min(features.length, 3); i++) {
    console.log(`\n--- Feature ${i}: "${features[i].name}" ---`);
    console.log(JSON.stringify(features[i], null, 2).substring(0, 2000));
}
