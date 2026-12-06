#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Search real mini-program packages for API usage snippets.

Reads rule text straight out of the archives (never extracts to disk), so the
untrusted rule bodies only ever pass through memory as text.

Usage:
    python -I tools/corpus_api_usage.py <corpus_dir> <pattern> [<pattern> ...]
    python -I tools/corpus_api_usage.py <corpus_dir> --list      # API inventory

Each pattern is a case-insensitive substring (not a regex). For every hit the
script prints the archive, the member, the rule title and a context window
with JSON string escapes decoded to real newlines so the JS is readable.

--list prints, per rule, which of the 159 JS API names (official APK) the rule text calls
(word-boundary match), which is how docs/miniapp/CORPUS.md was produced.
"""

import argparse
import base64
import io
import json
import pathlib
import re
import sys
import zipfile

CONTEXT = 220

# JS-visible API names (Java names + aliases). Word-boundary matched.
API_NAMES = """
decodeImg fcbw fetchCodeByWebView fetchViaX5 getFetchViaX5Error getX5PageHtml
hjImgBatchLoad hjImgCacheHit hjImgDecode hjImgLoad loadImg getResCode getCode
getUrl getParam getJsPlugin getJsLazyPlugin getVar getCookie getMyVar putMyVar
listMyVarKeys clearMyVar putVar clearVar showLoading hideLoading putVar2
decodeStr encodeStr base64Decode base64Encode aesDecode getCryptoJS aesEncode
rsaEncrypt rsaDecrypt refreshX5WebView refreshVideoSource refreshX5Desc refresh
refreshPage toast back backToHome setStrResult log setLastChapterResult
setPreResult setResult listen addListener setHomeResult setSearchResult updateItem
addItemAfter addItemBefore deleteItem deleteItemByCls _findItem _findItemsByCls
error setError copy saveImage exist fileExist bf batchFetch syncExecute be
batchExecute confirm showSelectOptions request fetchPC cacheM3u8 fixM3u8 bcm
batchCacheM3u8 post postRequest postPC buildUrl fetch closeMe fetchCookie ewr
executeWebRule writeFile writeHexFile getPath saveFile readFile deleteFile
setPageTitle getPageTitle setPagePicUrl setLastChapterRule setPageParams pdfh
parseDomForHtml pdfa parseDomForArray pd parseDom _pdfh _pd _pdfa _pdfl joinUrl
getUaObject hasHomeSub getHomeSub getPastes parsePaste sharePaste getLastRules
getRuleCount getItem clearItem setItem setPublicItem getPublicItem clearPublicItem
getAppVersion getColTypes isLogin requireDownload downloadFile loadJavaClass
findJavaClass evalPrivateJS hexToBytes hexToBase64 require deleteCache rc
requireCache fc fetchCache getIP md5 getPrivateJS xpath xpa xpathArray getHome
buildWebDav cacheCode0 getCpuAbi getSearchMode setSearchMode searchContains
getEpubChapters getEpubContent0 getEpubMetadata registerDNS justTestSign
registerTask unRegisterTask startProxyServer ipping getPrivacyPasswordLen
checkPrivacyPassword addWebProxyRule removeWebProxyRule refreshWebProxyRule
png2Ts refreshVideoUrl setPageReverse publishRule openAppIntent createQRCode
createQRCodeToFile startQRScanPage toCorrectJSONString getCurrentActivity
shareDirectory copyFiles refreshReadData proxyClearM3u8 isVideoOrMusic
initChaquopy isShorthand
""".split()


def decode_share_code(text):
    """Return (title, rule_json) when text is a share code, else None.

    Layout: <说明行>￥<typeKey>￥<content>, content = base64://@<title>@<base64(JSON)>.
    Some `.hiker` files in the wild hold this text instead of raw JSON.
    """
    if "￥" not in text:
        return None
    try:
        body = text.rsplit("￥", 1)[1].strip()
        if not body.startswith("base64://"):
            return None
        _, title, b64 = body.split("@", 2)
        pad = b64 + "=" * (-len(b64) % 4)
        return title, base64.b64decode(pad).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001 - malformed share code is just "not one"
        return None


def members(path):
    """Yield (archive, member-name, text) for every rule text in the corpus dir."""
    for arc in sorted(path.glob("*.hk*")):
        with zipfile.ZipFile(io.BytesIO(arc.read_bytes())) as zf:
            for info in zf.infolist():
                name = info.filename
                if not (name.endswith(".hiker") or name.endswith("rule.json") or name.endswith(".hkshell")):
                    continue
                try:
                    raw = zf.read(info).decode("utf-8", "replace")
                except Exception as e:  # noqa: BLE001 - a bad member must not stop the scan
                    yield arc.name, name, "<<unreadable: %s>>" % e
                    continue
                shared = decode_share_code(raw) if name.endswith(".hiker") else None
                # A share code becomes its decoded rule; the label keeps the file name.
                yield arc.name, name if shared is None else "%s(口令→%s)" % (name, shared[0]), shared[1] if shared else raw


def _title_of(text):
    m = re.search(r'"title"\s*:\s*"((?:[^"\\]|\\.)*)"', text[:4000])
    return m.group(1) if m else "?"


def show_grep(corpus, patterns):
    pats = [p.lower() for p in patterns]
    for arc, name, text in members(corpus):
        low = text.lower()
        for p in pats:
            start = 0
            n = 0
            while n < 4:
                i = low.find(p, start)
                if i < 0:
                    break
                lo, hi = max(0, i - CONTEXT), min(len(text), i + len(p) + CONTEXT)
                snippet = text[lo:hi].replace("\\n", "\n").replace("\\t", "    ").replace('\\"', '"')
                print("### %s :: %s :: [%s]  ← %s" % (arc, name, _title_of(text), p))
                print(snippet)
                print()
                start = i + len(p)
                n += 1


def show_list(corpus):
    # NB: `%` binds tighter than `|`, so the join must be parenthesised.
    pat = re.compile(r"\b(%s)\b" % ("|".join(
        re.escape(n) for n in sorted(API_NAMES, key=len, reverse=True))))

    # Rhino Java-interop usage classes, most severe first. "app-private" means the
    # rule reaches into Hiker's own classes, which no other host can provide.
    interop = [
        ("app-private", ("com.example.hikerview", "R.id.", "R.layout.")),
        ("JavaAdapter", ("JavaAdapter",)),
        ("jdk/sdk", ("importClass", "importPackage", "Packages.", "java.lang.", "java.util.",
                     "java.io.", "java.net.", "org.json.", "android.")),
        ("ext-runtime", ("loadJavaClass", "findJavaClass", "initChaquopy")),
    ]
    for arc, name, text in members(corpus):
        hits = sorted(set(pat.findall(text)))
        low = text.lower()
        inter = ["%s:%d" % (k, sum(low.count(w.lower()) for w in words)) for k, words in interop
                 if any(w.lower() in low for w in words)]
        print("%s :: %s :: [%s]  (%d)  interop=%s" % (arc, name, _title_of(text), len(hits), ",".join(inter) or "-"))
        print("  " + " ".join(hits))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("corpus", help="directory holding *.hkzip / *.hkpkg")
    ap.add_argument("pattern", nargs="*", help="case-insensitive substrings")
    ap.add_argument("--list", action="store_true", help="list API names used per rule")
    a = ap.parse_args(argv)
    corpus = pathlib.Path(a.corpus)
    if not corpus.is_dir():
        print("error: not a directory: %s" % corpus, file=sys.stderr)
        return 2
    if a.list:
        show_list(corpus)
    elif a.pattern:
        show_grep(corpus, a.pattern)
    else:
        ap.print_help()
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
