#!/usr/bin/env python3
"""Minimal APK patcher. Never installs, launches an emulator or starts a service."""
import argparse, hashlib, json, os, re, shutil, subprocess, zipfile
from pathlib import Path

P = Path(__file__).resolve().parent
BASE = Path('/root/rev/apk/海阔视界 Safe_hiker-8.83.apk')
EXPECTED = '758b21b7773e76d7c2c19b74bf79ca7d85dccfb3b25f8b5e7a16090b884b7b15'
CERT = '5621ca75e489e39c15d060a064c09344a3eb335655b2cd667968b0c768b26b1c'
TOOLS = Path('/root/rev/tools')
SDK = P / 'toolchain/android-35/android.jar'

def sha(data): return hashlib.sha256(data).hexdigest()
def run(*cmd):
    subprocess.run([str(x) for x in cmd], check=True)
def capture(*cmd):
    return subprocess.check_output([str(x) for x in cmd], text=True, stderr=subprocess.STDOUT)

def bridge_method(name, target, arg=True):
    signature = '(Ljava/lang/String;)Ljava/lang/String;' if arg else '()Ljava/lang/String;'
    registers = '2' if arg else '1'
    operands = '{p1}' if arg else '{}'
    return ('\n.method public ' + name + signature + '\n    .registers ' + registers +
            '\n    invoke-static ' + operands + ', Lcom/juyue/htmlui/HtmlUi;->' + target + signature +
            '\n    move-result-object v0\n    return-object v0\n.end method\n')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stub', action='store_true', help='isolated compile test; NOT final integration')
    args = parser.parse_args()
    if not os.environ.get('HTMLUI_KS_PASS'):
        raise SystemExit('Set HTMLUI_KS_PASS; secret is never printed')
    if sha(BASE.read_bytes()) != EXPECTED: raise SystemExit('baseline hash mismatch')
    if not SDK.is_file(): raise SystemExit('official Android SDK 35 jar required')
    mode = 'stub' if args.stub else 'preview'
    work = P / ('build-' + mode)
    if work.exists(): shutil.rmtree(work)
    work.mkdir()
    source = P / 'src/com/juyue/htmlui'
    demo = P / 'examples/mobile-demo'
    if not args.stub and not (demo / 'index.html').is_file():
        raise SystemExit('examples/mobile-demo/index.html not ready; no final APK built')
    sources = sorted(source.glob('*.java'))
    if args.stub:
        stub = work / 'stub/HtmlPageDialog.java'
        stub.parent.mkdir()
        stub.write_text('package com.juyue.htmlui; public final class HtmlPageDialog { public static void open(android.app.Activity a,String c) {} }\n')
        sources = [source / 'HtmlUi.java', stub]
    before_sources = {str(f.relative_to(P)): sha(f.read_bytes()) for f in sources if f.is_relative_to(P)}
    before_assets = {str(f.relative_to(demo)): sha(f.read_bytes()) for f in demo.rglob('*') if f.is_file()} if not args.stub else {}
    classes = work / 'classes'; classes.mkdir()
    run('javac', '-encoding', 'UTF-8', '-source', '8', '-target', '8', '-classpath', SDK,
        '-d', classes, *sources)
    jar = work / 'htmlui.jar'
    run('jar', 'cf', jar, '-C', classes, '.')
    dex = work / 'd8'; dex.mkdir()
    run(TOOLS / 'android-14/d8', '-JXmx1G', '--release', '--min-api', '26', '--lib', SDK,
        '--output', dex, jar)
    if [f.name for f in dex.glob('*.dex')] != ['classes.dex']:
        raise SystemExit('unexpected multidex output')
    with zipfile.ZipFile(BASE) as z:
        names = z.namelist()
        if len(names) != len(set(names)): raise SystemExit('duplicate baseline ZIP entry')
        dex_names = [n for n in names if re.fullmatch(r'classes(?:\d+)?\.dex', n)]
        maximum = max(int(re.search(r'\d+', n).group()) if re.search(r'\d+', n) else 1 for n in dex_names)
        if maximum != 15: raise SystemExit('expected baseline highest dex=15')
        (work / 'original15.dex').write_bytes(z.read('classes15.dex'))
    original = work / 'smali-original'
    run('java', '-jar', TOOLS / 'baksmali.jar', 'd', work / 'original15.dex', '-o', original)
    modified = work / 'smali-patched'; shutil.copytree(original, modified)
    h5 = modified / 'com/juyue/qjs/H5Bridge.smali'
    original_bridge = h5.read_text()
    for name in ('html', 'htmlShow', 'htmlDemo', 'htmlError', 'htmlVersion'):
        if re.search(r'\.method[^\n]*\b' + name + r'\(', original_bridge):
            raise SystemExit('bridge already patched: ' + name)
    additions = bridge_method('html', 'open') + bridge_method('htmlShow', 'show')
    additions += bridge_method('htmlDemo', 'demo', False) + bridge_method('htmlError', 'lastError', False)
    additions += '\n.method public htmlVersion()Ljava/lang/String;\n    .registers 1\n    const-string v0, "HtmlUi/0.2-preview"\n    return-object v0\n.end method\n'
    h5.write_text(original_bridge + additions)
    patched = work / 'classes15.dex'
    run('java', '-jar', TOOLS / 'smali.jar', 'a', modified, '-o', patched, '--api', '26')
    verify15 = work / 'verify15'
    run('java', '-jar', TOOLS / 'baksmali.jar', 'd', patched, '-o', verify15)
    unchanged_classes = 0
    for f in original.rglob('*.smali'):
        rel = f.relative_to(original)
        if str(rel) == 'com/juyue/qjs/H5Bridge.smali': continue
        if f.read_bytes() != (verify15 / rel).read_bytes(): raise SystemExit('other DEX class changed: ' + str(rel))
        unchanged_classes += 1
    if set(f.relative_to(original) for f in original.rglob('*.smali')) != set(f.relative_to(verify15) for f in verify15.rglob('*.smali')):
        raise SystemExit('class set changed in dex15')
    verified_bridge = (verify15 / 'com/juyue/qjs/H5Bridge.smali').read_text()
    method_re = r'(?ms)^\.method .*?^\.end method'
    existing_methods = re.findall(method_re, original_bridge)
    resulting_methods = set(re.findall(method_re, verified_bridge))
    if any(method not in resulting_methods for method in existing_methods):
        raise SystemExit('existing H5Bridge method changed')
    for name, target in [('html','open'),('htmlShow','show'),('htmlDemo','demo'),('htmlError','lastError')]:
        if 'Lcom/juyue/htmlui/HtmlUi;->' + target not in verified_bridge: raise SystemExit('bridge validation failed')
    verify16 = work / 'verify16'
    run('java', '-jar', TOOLS / 'baksmali.jar', 'd', dex / 'classes.dex', '-o', verify16)
    entries16 = sorted('L' + str(f.relative_to(verify16)).removesuffix('.smali') + ';' for f in verify16.rglob('*.smali'))
    if 'Lcom/juyue/htmlui/HtmlUi;' not in entries16 or 'Lcom/juyue/htmlui/HtmlPageDialog;' not in entries16:
        raise SystemExit('required class missing')
    for f in verify16.rglob('*.smali'):
        if not str(f.relative_to(verify16)).startswith('com/juyue/htmlui/'):
            raise SystemExit('unexpected class in dex16')
    unsigned = work / 'unsigned.apk'; removed = []; added = []
    with zipfile.ZipFile(BASE) as zin, zipfile.ZipFile(unsigned, 'w') as zout:
        for info in zin.infolist():
            if re.fullmatch(r'META-INF/[^/]+\.(RSA|DSA|EC|SF|MF)', info.filename, re.I):
                removed.append(info.filename); continue
            data = patched.read_bytes() if info.filename == 'classes15.dex' else zin.read(info.filename)
            zout.writestr(info, data)
        zout.write(dex / 'classes.dex', 'classes16.dex', compress_type=zipfile.ZIP_DEFLATED)
        added.append('classes16.dex')
        if not args.stub:
            for f in sorted(demo.rglob('*')):
                if not f.is_file(): continue
                name = 'assets/html-ui-demo/' + f.relative_to(demo).as_posix()
                if name in names: raise SystemExit('asset collision')
                zout.write(f, name, compress_type=zipfile.ZIP_DEFLATED); added.append(name)
    aligned = work / 'aligned.apk'
    output = P / ('hiker-htmlui-0.2-' + mode + '.apk')
    run('zipalign', '-f', '-p', '4', unsigned, aligned)
    run('apksigner', 'sign', '--ks', TOOLS / 'juyue.jks', '--ks-key-alias', 'juyue',
        '--ks-pass', 'env:HTMLUI_KS_PASS', '--v1-signing-enabled', 'false',
        '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true', '--v4-signing-enabled', 'false',
        '--out', output, aligned)
    result = capture('apksigner', 'verify', '--verbose', '--print-certs', output)
    (work / 'apksigner-verify.txt').write_text(result)
    if CERT not in result or not re.search(r'v2 scheme.*: true', result) or not re.search(r'v3 scheme.*: true', result):
        raise SystemExit('signature validation failed')
    run('zipalign', '-c', '-p', '4', output)
    preserved = 0
    with zipfile.ZipFile(BASE) as old, zipfile.ZipFile(output) as new:
        for name in old.namelist():
            if name in removed or name == 'classes15.dex': continue
            if old.read(name) != new.read(name): raise SystemExit('unrelated ZIP entry changed: ' + name)
            preserved += 1
        if set(new.namelist()) != (set(old.namelist()) - set(removed)) | set(added):
            raise SystemExit('unexpected ZIP entries')
    for f in sources:
        if f.is_relative_to(P) and sha(f.read_bytes()) != before_sources[str(f.relative_to(P))]:
            raise SystemExit('source changed during build; rerun')
    if not args.stub:
        after_assets = {str(f.relative_to(demo)): sha(f.read_bytes()) for f in demo.rglob('*') if f.is_file()}
        if before_assets != after_assets: raise SystemExit('assets changed during build; rerun')
    report = {'mode':mode, 'runtime':'0.2', 'apk':str(output), 'sha256':sha(output.read_bytes()),
              'baseline_sha256':EXPECTED, 'certificate_sha256':CERT, 'unchanged_entries':preserved,
              'unchanged_dex15_classes':unchanged_classes, 'unchanged_bridge_methods':len(existing_methods),
              'asset_sha256':before_assets, 'removed_signatures':removed,
              'added_entries':added, 'dex16_classes':entries16, 'source_sha256':before_sources,
              'manifest_unchanged':True, 'installed':False, 'device_tested':False}
    (work / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__': main()
