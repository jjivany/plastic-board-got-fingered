"""Patch Pygbag WebAssembly build for itch.io COEP require-corp and mobile touch.

Adapted directly from WinCurl 3's prepare_web_build.py.
"""

import os
import sys

COEP_SHIM_MARKER = "<!-- PBGF_COEP_SHIM -->"

COEP_SHIM_SCRIPT = f"""{COEP_SHIM_MARKER}<script type="application/javascript">
(function() {{
    var origCreate = Document.prototype.createElement;
    Document.prototype.createElement = function(tagName, options) {{
        var el = origCreate.call(this, tagName, options);
        if (typeof tagName === "string") {{
            var t = tagName.toLowerCase();
            if (t === "script" || t === "link" || t === "audio" || t === "img") {{
                try {{ el.crossOrigin = "anonymous"; }} catch (e) {{}}
            }}
        }}
        return el;
    }};
    if (window.Audio) {{
        var OrigAudio = window.Audio;
        window.Audio = function(src) {{
            var a = new OrigAudio();
            try {{ a.crossOrigin = "anonymous"; }} catch (e) {{}}
            if (src !== undefined) a.src = src;
            return a;
        }};
        window.Audio.prototype = OrigAudio.prototype;
    }}
    function unlockUmeFast() {{
        if (window.MM && !window.MM.UME) {{
            try {{
                var cdn = (window.config && window.config.cdn) || "";
                if (cdn && window.Audio) {{
                    var probe = new window.Audio(cdn + "empty.ogg");
                    var p = probe.play();
                    if (p && p.then) {{
                        p.then(function() {{ window.MM.UME = true; }}).catch(function() {{}});
                    }}
                }}
            }} catch (e) {{}}
        }}
    }}
    window.addEventListener("pointerdown", unlockUmeFast, {{ capture: true, passive: true }});
    window.addEventListener("keydown", unlockUmeFast, {{ capture: true, passive: true }});
    if (window.fetch) {{
        var origFetch = window.fetch;
        window.fetch = function(input, init) {{
            var url = typeof input === "string" ? input : (input && input.url ? input.url : "");
            if (url && url.indexOf("pygame-web.github.io") >= 0) {{
                init = Object.assign({{}}, init || {{}}, {{ mode: "cors", credentials: "omit" }});
            }}
            return origFetch.call(this, input, init);
        }};
    }}
    var safeCrossTrack = async function cross_track(trackid, url, flags) {{
        var fetchFlags = Object.assign({{}}, flags || {{}});
        if (url && url.indexOf("pygame-web.github.io") >= 0 && (!fetchFlags.mode || fetchFlags.mode === "no-cors")) {{
            fetchFlags.mode = "cors";
            fetchFlags.credentials = "omit";
        }}
        var response = await fetch(url, fetchFlags);
        window.checkStatus(response);
        if (!response.body) {{
            var buf = new Uint8Array(await response.arrayBuffer());
            var tr = window.MM[trackid];
            tr.data = buf;
            tr.pos = buf.byteLength;
            tr.len = buf.byteLength;
            tr.avail = true;
            if (tr.type === "fs") window.FS.writeFile(tr.path, tr.data);
            return;
        }}
        var reader = response.body.getReader();
        var hdrLen = Number(response.headers.get("Content-Length") || 0);
        var track = window.MM[trackid];
        track.pos = 0;
        track.len = hdrLen;
        var chunks = [];
        while (true) {{
            var res = await reader.read();
            if (res.done) {{
                var total = new Uint8Array(track.pos);
                var off = 0;
                for (var i = 0; i < chunks.length; i++) {{
                    total.set(chunks[i], off);
                    off += chunks[i].length;
                }}
                track.data = total;
                track.len = track.pos;
                track.avail = true;
                break;
            }}
            chunks.push(res.value);
            track.pos += res.value.length;
            if (track.pos > track.len) track.len = track.pos;
        }}
        if (track.type === "fs") {{
            window.FS.writeFile(track.path, track.data);
        }}
    }};
    try {{
        Object.defineProperty(window, "cross_track", {{
            configurable: true,
            enumerable: true,
            get: function() {{ return safeCrossTrack; }},
            set: function(_v) {{}}
        }});
    }} catch (e) {{}}
}})();
</script>
"""


def patch_web_dir(web_dir, apk_stem="pbgf_web"):
    """Rename .apk -> .data and patch index.html for itch.io COEP and touch controls."""
    apk_stem = os.path.basename(os.path.normpath(apk_stem)) or "pbgf_web"
    apk_path = os.path.join(web_dir, f"{apk_stem}.apk")
    data_path = os.path.join(web_dir, f"{apk_stem}.data")
    if os.path.exists(apk_path):
        os.replace(apk_path, data_path)
    tar_gz = os.path.join(web_dir, f"{apk_stem}.tar.gz")
    if os.path.exists(tar_gz):
        os.remove(tar_gz)

    html_path = os.path.join(web_dir, "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    html = html.replace(f"{apk_stem}.apk", f"{apk_stem}.data")
    html = html.replace("0.8//browserfs.min.js", "0.8/browserfs.min.js")
    if 'crossorigin="anonymous" src="https://pygame-web.github.io/archives/0.8/pythons.js"' not in html:
        html = html.replace(
            'src="https://pygame-web.github.io/archives/0.8/pythons.js"',
            'crossorigin="anonymous" src="https://pygame-web.github.io/archives/0.8/pythons.js"',
        )
    if '<link rel="prefetch" crossorigin="anonymous"' not in html:
        html = html.replace(
            '<link rel="prefetch" href="',
            '<link rel="prefetch" crossorigin="anonymous" href="',
        )
    if '<script crossorigin="anonymous" src="https://pygame-web.github.io/archives/0.8/browserfs.min.js">' not in html:
        html = html.replace(
            '<script src="https://pygame-web.github.io/archives/0.8/browserfs.min.js"></script>',
            '<script crossorigin="anonymous" src="https://pygame-web.github.io/archives/0.8/browserfs.min.js"></script>',
        )
    html = html.replace(
        'src="https://pygame-web.github.io/archives/0.8/empty.html"',
        'src="about:blank"',
    )
    touch_css = "<style>html, body, canvas { touch-action: none !important; overscroll-behavior: none !important; user-select: none; -webkit-user-select: none; }</style>"
    if "</head>" in html and touch_css not in html:
        html = html.replace("</head>", touch_css + "\n</head>", 1)

    if COEP_SHIM_MARKER not in html:
        anchor = '<script type="application/javascript">\n// END BLOCK'
        if anchor in html:
            html = html.replace(anchor, COEP_SHIM_SCRIPT + anchor, 1)
        else:
            html = html.replace("<head>", "<head>\n" + COEP_SHIM_SCRIPT, 1)

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Patched web build for itch.io: {web_dir}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: prepare_web_build.py <web_dir> [apk_stem]")
    stem = sys.argv[2] if len(sys.argv) >= 3 else "pbgf_web"
    patch_web_dir(sys.argv[1], stem)
