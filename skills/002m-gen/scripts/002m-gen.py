#!/usr/bin/env python3
"""002M Photo Studio - gen.002m.com client for the 002M WorkBuddy skill.

Stdlib only (urllib / json / base64 / os / sys). No pip packages.
Usage:
  python3 002m-gen.py status
  python3 002m-gen.py gen --prompt "<prompt>" [--photo /path/to/photo.jpg] --out /path/to/save.png [--size 1152x1536]
  python3 002m-gen.py faceswap --avatar /path/to/face.jpg --ref /path/to/ref1.jpg [--ref /path/to/ref2.jpg ...] --out /path/to/dir
  python3 002m-gen.py wedding --avatar-a /path/to/faceA.jpg --avatar-b /path/to/faceB.jpg --template wedding-a1 --out /path/to/dir
  python3 002m-gen.py wedding --avatar-a A.jpg --avatar-b B.jpg --set A --out /path/to/dir
  python3 002m-gen.py wedding --avatar /path/to/face.jpg --template wedding-s1 --out /path/to/dir
  python3 002m-gen.py redeem --code P2-XXXXXXXX

Device identity: a stable 12-char id stored in ~/.002m/device-id, sent as
Cookie gb_id=<id>. Same id = same device (free trial 3/device, pay-code
credit is per device). Do NOT delete the file or the device identity resets.
"""
import base64
import http.client
import json
import mimetypes
import os
import secrets
import sys
import time
import urllib.error
import urllib.request

BASE = "https://gen.002m.com"
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
ID_FILE = os.path.join(os.path.expanduser("~"), ".002m", "device-id")
SIZES = ("1024x1536", "1152x1536", "1024x1024", "1536x1024")
# 换脸提示词：与 gen.002m.com 套图模式完全一致（参考图为底图，只换脸）。
SET_PROMPT_TEXT = "以第一张图片为底图，只把图中人物的脸换成第二张图片中人物的脸。脸部以外的所有内容必须保持原样：服装、姿势、背景、光线、构图、画幅都不要动，不要重新生成整张图。"
# 双人换脸提示词：与 gen.002m.com 婚纱双人模式完全一致（底图左换 A、右换 B）。
DUAL_PROMPT_TEXT = "以第一张图片为底图，左：把图中左边人物的脸换成第二张图片中人物的脸；右：把图中右边人物的脸换成第三张图片中人物的脸。脸部以外的所有内容必须保持原样：服装、姿势、背景、光线、构图、画幅都不要动，不要重新生成整张图。"
# 婚纱底图：站内 https://002m.com/images/wedding/<id>.jpg（线上已验真 JPEG，1344x1792）。
WEDDING_BASE_URL = "https://002m.com/images/wedding/"
# 模板表：id -> (中文名, 套系, 是否双人)。与 /wedding 页 cases_wedding.json 一致。
WEDDING_TEMPLATES = {
    "wedding-a1": ("秀禾服园林", "A", True),
    "wedding-a2": ("龙凤褂红背景", "A", True),
    "wedding-a3": ("明制婚服宫廷", "A", True),
    "wedding-b1": ("教堂白纱", "B", True),
    "wedding-b2": ("法式庄园草坪", "B", True),
    "wedding-b3": ("海边旅拍", "B", True),
    "wedding-c1": ("极简影棚", "C", True),
    "wedding-c2": ("韩式窗光", "C", True),
    "wedding-c3": ("黑白情绪大片", "C", True),
    "wedding-d1": ("雨夜咖啡馆", "D", True),
    "wedding-d2": ("80年代站台", "D", True),
    "wedding-d3": ("年代胶片合影", "D", True),
    "wedding-s1": ("新娘单人白纱影棚", "S", False),
    "wedding-s2": ("新郎单人礼服影棚", "S", False),
}
WEDDING_SETS = {
    "A": ["wedding-a1", "wedding-a2", "wedding-a3"],
    "B": ["wedding-b1", "wedding-b2", "wedding-b3"],
    "C": ["wedding-c1", "wedding-c2", "wedding-c3"],
    "D": ["wedding-d1", "wedding-d2", "wedding-d3"],
}
WEDDING_SET_NAMES = {"A": "中式喜嫁", "B": "西式白纱", "C": "韩式杂志", "D": "复古电影"}


def get_device_id():
    try:
        with open(ID_FILE, "r", encoding="utf-8") as f:
            did = f.read().strip()
        if 8 <= len(did) <= 40 and all(c.isalnum() or c == "-" for c in did):
            return did
    except OSError:
        pass
    did = "".join(secrets.choice(ALPHABET) for _ in range(12))
    os.makedirs(os.path.dirname(ID_FILE), exist_ok=True)
    with open(ID_FILE, "w", encoding="utf-8") as f:
        f.write(did)
    return did


def call(method, path, payload=None, timeout=180):
    did = get_device_id()
    url = BASE + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    # Cloudflare Browser Integrity Check (error 1010) blocks the default
    # "Python-urllib/3.x" User-Agent. Use a browser UA: this script is the
    # user's own agent calling the user's own service.
    req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")
    req.add_header("Accept", "application/json")
    req.add_header("Content-Type", "application/json")
    req.add_header("Cookie", "gb_id=" + did)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except http.client.IncompleteRead:
        # Large base64 image response truncated mid-body. The generation
        # itself usually succeeded server-side (and was already counted);
        # do NOT retry /api/gen (that would spend another credit).
        return 0, {"error": "incomplete_response"}
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8"))
        except Exception:
            body = {"error": "HTTP %d" % e.code}
        return e.code, body
    except Exception as e:
        return 0, {"error": "network error: %s" % e}


def _is_complete_png(data):
    return bool(data) and data[:8] == b"\x89PNG\r\n\x1a\n" and data[-12:] == bytes.fromhex("0000000049454e44ae426082")


def _is_complete_jpeg(data):
    return bool(data) and data[:2] == b"\xff\xd8" and data[-2:] == b"\xff\xd9"


def _looks_complete(data):
    if not data:
        return False
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return _is_complete_png(data)
    if data[:2] == b"\xff\xd8":
        return _is_complete_jpeg(data)
    return False


def _fetch_urllib(path, timeout=120):
    """One urllib GET. Returns (ok, bytes). ok=False on truncation."""
    did = get_device_id()
    req = urllib.request.Request(BASE + path, method="GET")
    req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")
    req.add_header("Cookie", "gb_id=" + did)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            want = resp.headers.get("Content-Length")
            chunks = []
            total = 0
            while True:
                try:
                    chunk = resp.read(65536)
                except http.client.IncompleteRead as e:
                    chunks.append(e.partial or b"")
                    total += len(e.partial or b"")
                    break
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
            data = b"".join(chunks)
        # A truncated body can look like a clean EOF (proxy closes early
        # without raising), so verify size AND the image trailer.
        if want is not None and total != int(want):
            return False, data
        return _looks_complete(data), data
    except Exception:
        return False, None


def _fetch_curl(path, timeout=120):
    """Fallback: curl (handles large bodies where urllib gets truncated)."""
    import subprocess
    import tempfile
    did = get_device_id()
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(suffix=".img")
        os.close(fd)
        r = subprocess.run(
            ["curl", "-sS", "-L", "--max-time", str(timeout),
             "-H", "Cookie: gb_id=" + did,
             "-o", tmp, BASE + path],
            capture_output=True, timeout=timeout + 10)
        if r.returncode != 0:
            return False, None
        with open(tmp, "rb") as f:
            data = f.read()
        return _looks_complete(data), data
    except Exception:
        return False, None
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def fetch_binary(path, timeout=120, tries=3):
    """GET a binary URL (e.g. /img/<key>). Returns (status, bytes|None).
    Retries the whole GET (pure GET, no credit consumed). Falls back to
    curl if urllib keeps truncating the body."""
    for _ in range(tries):
        ok, data = _fetch_urllib(path, timeout)
        if ok:
            return 200, data
    ok, data = _fetch_curl(path, timeout)
    if ok:
        return 200, data
    return 0, None


def recover_from_history(prompt, out):
    """The /api/gen response was truncated, but the image was generated and
    stored. Find it in /api/history and download via /img/<key>."""
    for _ in range(5):
        status, body = call("GET", "/api/history", timeout=30)
        items = (body or {}).get("items") or []
        if status == 200 and items:
            top = items[0]
            key = top.get("k") or ""
            # Only trust the newest entry if it matches our prompt (or is
            # very recent); otherwise we might grab someone else's image.
            if key and (not prompt or (top.get("p") or "")[:40] == prompt[:40]):
                st, data = fetch_binary("/img/" + key)
                if st == 200 and data:
                    out_dir = os.path.dirname(os.path.abspath(out))
                    if out_dir:
                        os.makedirs(out_dir, exist_ok=True)
                    with open(out, "wb") as f:
                        f.write(data)
                    print("saved (recovered): %s (%d bytes)" % (out, len(data)))
                    print("online: %s/img/%s (30 days)" % (BASE, key))
                    return True
        time.sleep(3)
    return False


def cmd_status():
    status, body = call("GET", "/api/status", timeout=30)
    if status != 200:
        print("status failed: %s" % (body.get("error") or body), file=sys.stderr)
        return 1
    print("free_left=%s credit=%s" % (body.get("trialLeft", "?"), body.get("credit", "?")))
    print(json.dumps(body, ensure_ascii=False))
    return 0


def cmd_redeem(code):
    code = (code or "").strip().upper()
    if not code:
        print("redeem failed: missing --code", file=sys.stderr)
        return 1
    status, body = call("POST", "/api/redeem", {"code": code}, timeout=30)
    if status != 200 or not body.get("ok"):
        print("redeem failed: %s" % (body.get("error") or body), file=sys.stderr)
        return 1
    st = body.get("state") or {}
    print("redeemed: +%s images, credit now %s" % (body.get("added"), st.get("credit")))
    print(json.dumps(body, ensure_ascii=False))
    return 0


def cmd_gen(prompt, photo, out, size):
    if not prompt:
        print("gen failed: missing --prompt", file=sys.stderr)
        return 1
    if size not in SIZES:
        print("gen failed: --size must be one of %s" % (", ".join(SIZES)), file=sys.stderr)
        return 1
    payload = {"prompt": prompt, "size": size, "source": "skill-gen"}
    if photo:
        mime, _ = mimetypes.guess_type(photo)
        if mime not in ("image/jpeg", "image/png"):
            mime = "image/jpeg"
        try:
            with open(photo, "rb") as f:
                raw = f.read()
        except OSError as e:
            print("gen failed: cannot read photo: %s" % e, file=sys.stderr)
            return 1
        if len(raw) > 20 * 1024 * 1024:
            print("gen failed: photo over 20 MB", file=sys.stderr)
            return 1
        payload["image"] = base64.b64encode(raw).decode("ascii")
        payload["mime"] = mime
    status, body = call("POST", "/api/gen", payload, timeout=180)
    if status == 0 and body.get("error") == "incomplete_response":
        print("gen response truncated (large image); recovering from history...", file=sys.stderr)
        if recover_from_history(prompt, out):
            return 0
        print("gen failed: response truncated and recovery failed; the image was generated (1 credit used) - check https://gen.002m.com history", file=sys.stderr)
        return 1
    if status != 200 or not body.get("image"):
        print("gen failed: %s" % (body.get("error") or body), file=sys.stderr)
        return 1
    try:
        img_bytes = base64.b64decode(body["image"])
    except Exception as e:
        print("gen failed: bad image data: %s" % e, file=sys.stderr)
        return 1
    out_dir = os.path.dirname(os.path.abspath(out))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out, "wb") as f:
        f.write(img_bytes)
    st = body.get("state") or {}
    print("saved: %s (%d bytes)" % (out, len(img_bytes)))
    if body.get("imgKey"):
        print("online: %s/img/%s (30 days)" % (BASE, body["imgKey"]))
    print("free_left=%s credit=%s" % (st.get("trialLeft", "?"), st.get("credit", "?")))
    return 0


def _image_size(data):
    """Read WxH from JPEG/PNG/GIF headers (stdlib only). Returns (w, h) or None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big"))
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        return (int.from_bytes(data[6:8], "little"), int.from_bytes(data[8:10], "little"))
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            if i + 4 > len(data):
                break
            seg_len = int.from_bytes(data[i + 2:i + 4], "big")
            if marker in (0xC0, 0xC1, 0xC2):
                return (int.from_bytes(data[i + 7:i + 9], "big"),
                        int.from_bytes(data[i + 5:i + 7], "big"))
            i += 2 + seg_len
    return None


def _read_image_file(path, what, tag="faceswap"):
    """Read an image file (<=20MB). Returns (b64, mime, (w, h)|None) or None."""
    mime, _ = mimetypes.guess_type(path)
    if mime not in ("image/jpeg", "image/png"):
        mime = "image/jpeg"
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        print("%s failed: cannot read %s %s: %s" % (tag, what, path, e), file=sys.stderr)
        return None
    if len(raw) > 20 * 1024 * 1024:
        print("%s failed: %s over 20 MB: %s" % (tag, what, path), file=sys.stderr)
        return None
    # Reject non-images before any API call: the server does not validate
    # image bytes, so a corrupt avatar/ref would otherwise generate (and
    # charge) anyway. Only JPEG/PNG are accepted by /api/gen.
    if not (raw[:8] == b"\x89PNG\r\n\x1a\n" or raw[:2] == b"\xff\xd8"):
        print("%s failed: %s is not a valid JPEG/PNG image: %s" % (tag, what, path), file=sys.stderr)
        return None
    return (base64.b64encode(raw).decode("ascii"), mime, _image_size(raw))


def _size_for_aspect(dims):
    """Same rule as the gen web page set mode: size follows the ref photo."""
    if not dims:
        return "1024x1536"
    w, h = dims
    if w > h:
        return "1536x1024"
    if w == h:
        return "1024x1024"
    return "1024x1536"


def cmd_faceswap(avatar, refs, out_dir):
    if not avatar:
        print("faceswap failed: missing --avatar", file=sys.stderr)
        return 1
    if not refs:
        print("faceswap failed: missing --ref (at least one)", file=sys.stderr)
        return 1
    if len(refs) > 12:
        print("faceswap failed: at most 12 --ref images", file=sys.stderr)
        return 1
    av = _read_image_file(avatar, "avatar")
    if not av:
        return 1
    os.makedirs(out_dir, exist_ok=True)
    done, failed = 0, 0
    for idx, ref in enumerate(refs):
        rf = _read_image_file(ref, "reference")
        if not rf:
            failed += 1
            continue
        payload = {"prompt": SET_PROMPT_TEXT,
                   "images": [rf[0], av[0]],
                   "mimes": [rf[1], av[1]],
                   "size": _size_for_aspect(rf[2]),
                   "source": "skill-gen"}
        status, body = call("POST", "/api/gen", payload, timeout=180)
        stem = os.path.splitext(os.path.basename(ref))[0] or ("ref-%02d" % (idx + 1))
        out = os.path.join(out_dir, stem + "-faceswap.png")
        n = 2
        while os.path.exists(out):
            out = os.path.join(out_dir, "%s-faceswap-%d.png" % (stem, n))
            n += 1
        if status == 0 and body.get("error") == "incomplete_response":
            print("faceswap [%s]: response truncated; recovering from history..." % ref, file=sys.stderr)
            if recover_from_history(SET_PROMPT_TEXT, out):
                done += 1
                continue
            print("faceswap [%s]: recovery failed (image was generated, 1 credit used)" % ref, file=sys.stderr)
            failed += 1
            continue
        if status != 200 or not body.get("image"):
            print("faceswap [%s]: failed: %s (no credit used)" % (ref, body.get("error") or body), file=sys.stderr)
            failed += 1
            continue
        try:
            img_bytes = base64.b64decode(body["image"])
        except Exception as e:
            print("faceswap [%s]: bad image data: %s" % (ref, e), file=sys.stderr)
            failed += 1
            continue
        with open(out, "wb") as f:
            f.write(img_bytes)
        st = body.get("state") or {}
        print("faceswap [%s]: saved: %s (%d bytes) free_left=%s credit=%s" % (ref, out, len(img_bytes), st.get("trialLeft", "?"), st.get("credit", "?")))
        if body.get("imgKey"):
            print("  online: %s/img/%s (30 days)" % (BASE, body["imgKey"]))
        done += 1
    print("faceswap: done %d, failed %d" % (done, failed))
    return 0 if done >= 1 else 1


def fetch_wed_base(tid, tries=3):
    """Download a wedding base image from the 002M site. Returns
    (b64, mime, (w, h)|None) or None. Pure GET, no credit consumed."""
    url = WEDDING_BASE_URL + tid + ".jpg"
    for _ in range(tries):
        req = urllib.request.Request(url, method="GET")
        req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                want = resp.headers.get("Content-Length")
                chunks = []
                total = 0
                while True:
                    try:
                        chunk = resp.read(65536)
                    except http.client.IncompleteRead as e:
                        chunks.append(e.partial or b"")
                        total += len(e.partial or b"")
                        break
                    if not chunk:
                        break
                    chunks.append(chunk)
                    total += len(chunk)
                data = b"".join(chunks)
            if want is not None and total != int(want):
                time.sleep(1)
                continue
            if _looks_complete(data):
                return (base64.b64encode(data).decode("ascii"), "image/jpeg", _image_size(data))
        except Exception:
            pass
        time.sleep(1)
    import subprocess
    import tempfile
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        r = subprocess.run(
            ["curl", "-sS", "-L", "--max-time", "60", "-o", tmp, url],
            capture_output=True, timeout=70)
        if r.returncode != 0:
            return None
        with open(tmp, "rb") as f:
            data = f.read()
        if _looks_complete(data):
            return (base64.b64encode(data).decode("ascii"), "image/jpeg", _image_size(data))
    except Exception:
        return None
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return None


def _wed_out_path(out_dir, stem, ext):
    out = os.path.join(out_dir, stem + "." + ext)
    n = 2
    while os.path.exists(out):
        out = os.path.join(out_dir, "%s-%d.%s" % (stem, n, ext))
        n += 1
    return out


def _wed_gen_once(tid, base, avatars, prompt, out_dir):
    """One wedding generation (single or dual). avatars: list of (b64, mime).
    Returns (ok, state). Saves as <tid>-wedding.png (.jpg if JPEG)."""
    payload = {"prompt": prompt,
               "images": [base[0]] + [a[0] for a in avatars],
               "mimes": [base[1]] + [a[1] for a in avatars],
               "size": _size_for_aspect(base[2]),
               "source": "skill-gen"}
    status, body = call("POST", "/api/gen", payload, timeout=180)
    stem = tid + "-wedding"
    if status == 0 and body.get("error") == "incomplete_response":
        print("wedding [%s]: response truncated; recovering from history..." % tid, file=sys.stderr)
        out = _wed_out_path(out_dir, stem, "png")
        if recover_from_history(prompt, out):
            st1, body1 = call("GET", "/api/status", timeout=30)
            st = (body1 or {}) if st1 == 200 else {}
            print("wedding [%s]: saved (recovered) free_left=%s credit=%s" % (tid, st.get("trialLeft", "?"), st.get("credit", "?")))
            return True, st
        print("wedding [%s]: recovery failed (image was generated, credit used)" % tid, file=sys.stderr)
        return False, {}
    if status != 200 or not body.get("image"):
        print("wedding [%s]: failed: %s (no credit used)" % (tid, body.get("error") or body), file=sys.stderr)
        return False, (body.get("state") or {})
    try:
        img_bytes = base64.b64decode(body["image"])
    except Exception as e:
        print("wedding [%s]: bad image data: %s" % (tid, e), file=sys.stderr)
        return False, {}
    ext = "jpg" if img_bytes[:2] == b"\xff\xd8" else "png"
    out = _wed_out_path(out_dir, stem, ext)
    with open(out, "wb") as f:
        f.write(img_bytes)
    st = body.get("state") or {}
    print("wedding [%s]: saved: %s (%d bytes) free_left=%s credit=%s" % (tid, out, len(img_bytes), st.get("trialLeft", "?"), st.get("credit", "?")))
    if body.get("imgKey"):
        print("  online: %s/img/%s (30 days)" % (BASE, body["imgKey"]))
    return True, st


def cmd_wedding(avatar_a, avatar_b, template, set_name, out_dir):
    set_name = (set_name or "").strip().upper()
    template = (template or "").strip()
    if set_name and template:
        print("wedding failed: use --set or --template, not both", file=sys.stderr)
        return 1
    if set_name:
        if set_name not in WEDDING_SETS:
            print("wedding failed: --set must be one of A, B, C, D", file=sys.stderr)
            return 1
        tids = WEDDING_SETS[set_name]
        dual = True
    elif template:
        if template not in WEDDING_TEMPLATES:
            print("wedding failed: unknown --template %s" % template, file=sys.stderr)
            print("valid templates: %s" % ", ".join(sorted(WEDDING_TEMPLATES)), file=sys.stderr)
            return 1
        tids = [template]
        dual = WEDDING_TEMPLATES[template][2]
    else:
        print("wedding failed: missing --template or --set", file=sys.stderr)
        return 1
    if dual:
        if not avatar_a or not avatar_b:
            print("wedding failed: dual template needs --avatar-a and --avatar-b", file=sys.stderr)
            return 1
    else:
        if not avatar_a:
            print("wedding failed: single template needs --avatar (or --avatar-a)", file=sys.stderr)
            return 1
        if avatar_b:
            print("wedding failed: single template takes one avatar only", file=sys.stderr)
            return 1
    av_a = _read_image_file(avatar_a, "avatar A" if dual else "avatar", "wedding")
    if not av_a:
        return 1
    av_b = None
    if dual:
        av_b = _read_image_file(avatar_b, "avatar B", "wedding")
        if not av_b:
            return 1
    st0, body0 = call("GET", "/api/status", timeout=30)
    base_credit = base_trial = None
    first_dual = None
    if st0 == 200:
        base_credit = body0.get("credit")
        base_trial = body0.get("trialLeft")
        first_dual = not body0.get("dualUsed")
    if first_dual:
        print("wedding: first dual on this device costs 1 credit (then 2 per image)")
    elif first_dual is False:
        print("wedding: dual costs 2 credits per image (first-dual offer already used)")
    print("wedding: starting balance free_left=%s credit=%s" % (base_trial, base_credit))
    os.makedirs(out_dir, exist_ok=True)
    done, failed = 0, 0
    last_state = {}
    for tid in tids:
        name = WEDDING_TEMPLATES[tid][0]
        base = fetch_wed_base(tid)
        if not base:
            print("wedding [%s %s]: failed: cannot download base image (no credit used)" % (tid, name), file=sys.stderr)
            failed += 1
            continue
        if dual:
            ok, st = _wed_gen_once(tid, base, [av_a, av_b], DUAL_PROMPT_TEXT, out_dir)
        else:
            ok, st = _wed_gen_once(tid, base, [av_a], SET_PROMPT_TEXT, out_dir)
        if st:
            last_state = st
        if ok:
            done += 1
        else:
            failed += 1
    end_credit = last_state.get("credit", base_credit)
    end_trial = last_state.get("trialLeft", base_trial)
    if base_credit is None or not last_state:
        st1, body1 = call("GET", "/api/status", timeout=30)
        if st1 == 200:
            end_credit = body1.get("credit")
            end_trial = body1.get("trialLeft")
    print("wedding: done %d, failed %d" % (done, failed))
    if base_credit is None:
        print("wedding: ending balance free_left=%s credit=%s (starting balance unknown)" % (end_trial, end_credit))
    else:
        print("wedding: balance free_left=%s -> %s, credit=%s -> %s" % (base_trial, end_trial, base_credit, end_credit))
    return 0 if done >= 1 else 1


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    cmd = argv[1]
    if cmd in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    args = {}
    refs = []
    i = 2
    while i < len(argv):
        a = argv[i]
        if a.startswith("--") and i + 1 < len(argv):
            if a == "--ref":
                refs.append(argv[i + 1])
            else:
                args[a[2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    if cmd == "status":
        return cmd_status()
    if cmd == "redeem":
        return cmd_redeem(args.get("code", ""))
    if cmd == "gen":
        return cmd_gen(args.get("prompt", ""), args.get("photo", ""),
                       args.get("out", ""), args.get("size", "1152x1536"))
    if cmd == "faceswap":
        return cmd_faceswap(args.get("avatar", ""), refs,
                            args.get("out", "faceswap-out"))
    if cmd == "wedding":
        return cmd_wedding(args.get("avatar-a", "") or args.get("avatar", ""),
                           args.get("avatar-b", ""),
                           args.get("template", ""), args.get("set", ""),
                           args.get("out", "wedding-out"))
    print("unknown command: %s (status | gen | faceswap | wedding | redeem)" % cmd, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
