import os, re, subprocess, time, glob, sys
from PIL import Image, ImageOps

SHOT = "/storage/emulated/0/Pictures/Screenshots"
LOG = os.path.expanduser("~/pair-watch.log")
TMP = os.path.expanduser("~/pair-crop.png")

def log(*a):
    msg = f"{time.strftime('%H:%M:%S')} " + " ".join(str(x) for x in a)
    print(msg, flush=True)
    with open(LOG, "a") as f:
        f.write(msg + "\n")

def ocr(path, psm="6", whitelist=None):
    cmd = ["tesseract", path, "stdout", "--psm", psm]
    if whitelist:
        cmd += ["-c", f"tessedit_char_whitelist={whitelist}"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    return r.stdout

def extract(path):
    im = Image.open(path)
    w, h = im.size
    # pass 1: dialog band -> IP:port
    crop = im.crop((int(w*0.04), int(h*0.34), int(w*0.96), int(h*0.62))).convert("L")
    crop = ImageOps.invert(crop)
    crop = crop.resize((crop.width*2, crop.height*2))
    crop.save(TMP)
    txt = ocr(TMP)
    flat = re.sub(r"\s+", " ", txt)
    ips = re.findall(r"(\d{1,3}(?:\.\d{1,3}){2}\.\d{1,3})\s*[:;.]\s*(\d{4,5})", flat)
    # pass 2: code band -> 6 digits
    crop2 = im.crop((int(w*0.08), int(h*0.40), int(w*0.55), int(h*0.50))).convert("L")
    crop2 = ImageOps.invert(crop2)
    crop2 = crop2.point(lambda x: 255 if x > 140 else 0)
    crop2 = crop2.resize((crop2.width*3, crop2.height*3))
    crop2.save(TMP)
    txt2 = ocr(TMP, whitelist="0123456789")
    codes = [c for c in re.findall(r"\d{6}", txt2)]
    # filter junk long digit runs: exact tokens of len 6 preferred
    toks = [t for t in re.split(r"\s+", txt2) if re.fullmatch(r"\d{6}", t)]
    if toks:
        codes = toks
    return ips, codes

def try_pair(path):
    ips, codes = extract(path)
    log("found ips", ips, "codes", codes)
    if not ips or not codes:
        return False
    for ip, port in ips:
        addr = f"{ip}:{port}"
        for code in codes[:2]:
            log("trying pair", addr, code)
            r = subprocess.run(["adb", "pair", addr, code],
                               capture_output=True, text=True, timeout=30)
            out = (r.stdout + r.stderr).strip()
            log("pair result:", out)
            if "uccessfully paired" in out:
                log("PAIRING SUCCESS", addr)
                return True
            r = subprocess.run(["adb", "pair", addr], input=code + "\n",
                               capture_output=True, text=True, timeout=30)
            out = (r.stdout + r.stderr).strip()
            log("pair(stdin) result:", out)
            if "uccessfully paired" in out:
                log("PAIRING SUCCESS (stdin)", addr)
                return True
    return False

seen_files = set(glob.glob(os.path.join(SHOT, "*.png")))
log("watching, baseline", len(seen_files), "files")
deadline = time.time() + 600
while time.time() < deadline:
    files = set(glob.glob(os.path.join(SHOT, "*.png")))
    new = files - seen_files
    seen_files = files
    for f in sorted(new):
        time.sleep(1.5)
        log("new screenshot:", f)
        try:
            if try_pair(f):
                log("DONE")
                sys.exit(0)
        except Exception as e:
            log("error:", e)
    time.sleep(0.5)
log("timeout, no pairing")
