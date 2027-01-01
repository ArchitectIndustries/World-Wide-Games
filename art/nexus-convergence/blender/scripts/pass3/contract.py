"""Python mirror of the fighter-GLB checks in tests/qa-regression/nexus-convergence.test.cjs (no Node on this PC)."""
import json, struct, os, sys
root = sys.argv[1]
ACTIONS = ['Idle', 'Run', 'Jump', 'Fall', 'Land', 'Dash', 'Light1', 'Light2', 'Light3', 'Heavy', 'Special', 'AirAttack', 'Guard', 'Hit', 'Knockdown', 'GetUp', 'Pickup', 'Carry', 'Throw', 'Transform', 'AscIdle', 'Victory', 'KO']
NAMES = {'arcanon': 'Arcanon', 'raijin-kade': 'RaijinKade', 'colt-vesper': 'ColtVesper', 'aegis-9': 'Aegis9', 'hex-volt': 'HexVolt', 'embermaw': 'Embermaw', 'nexis': 'Nexis', 'xylar-voss': 'XylarVoss'}
bad = 0
for id_, name in NAMES.items():
    p = os.path.join(root, 'assets/nexus-convergence', id_ + '.glb')
    buf = open(p, 'rb').read()
    j = json.loads(buf[20:20 + struct.unpack_from('<I', buf, 12)[0]])
    an = {a['name'] for a in j['animations']}
    mats = j['materials']
    baked = any(m.get('pbrMetallicRoughness', {}).get('baseColorTexture') and m.get('pbrMetallicRoughness', {}).get('metallicRoughnessTexture') and m.get('normalTexture') for m in mats)
    checks = {
        'size': len(buf) < 4 * 1024 * 1024,
        'actions': not [a for a in ACTIONS if a not in an],
        'portrait': os.path.exists(os.path.join(root, 'assets/nexus-convergence/renders', id_ + '-portrait.webp')),
        'images': len(j['images']) >= (3 if baked else 8),
        'textured': baked or sum(1 for m in mats if m.get('pbrMetallicRoughness', {}).get('baseColorTexture')) >= 6,
        'normal': any(m.get('normalTexture') for m in mats),
        'ascendant': any(m['name'] == name + '_Ascendant' for m in j['meshes']),
    }
    failed = [k for k, v in checks.items() if not v]
    bad += bool(failed)
    print(id_, 'ok' if not failed else 'FAIL ' + ','.join(failed))
sys.exit(1 if bad else 0)
