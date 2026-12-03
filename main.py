import time, requests, urllib3
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from Crypto.Cipher import AES
import os

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---------- ثوابت ----------
K = b'Yg&tc%DEuh6%Zc^8'
V = b'6oyZDr22E3ychjM%'
CLIENT_ID = "100067"
BASE_CLIENT = "https://clientbp.ppmainecoonghj.com"
BASE_LOGIN  = "https://loginbp.ppmainecoonghj.com"
JWT_API     = "https://all-in-one-jwt.vercel.app/token"
INFO_API    = "https://nirob-x-info.vercel.app/info"

app = FastAPI(title="FF Tools")

# ---------- Protobuf ----------
def _vr(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: return bytes(out)

def _pb(fields: dict) -> bytes:
    p = bytearray()
    for f, v in fields.items():
        if isinstance(v, bool):
            p += _vr((f << 3) | 0) + _vr(1 if v else 0)
        elif isinstance(v, int):
            p += _vr((f << 3) | 0) + _vr(v)
        elif isinstance(v, str):
            d = v.encode(); p += _vr((f << 3) | 2) + _vr(len(d)) + d
        elif isinstance(v, (bytes, bytearray)):
            d = bytes(v); p += _vr((f << 3) | 2) + _vr(len(d)) + d
    return bytes(p)

def _rv(data, pos):
    r = s = 0
    while pos < len(data):
        b = data[pos]; pos += 1; r |= (b & 0x7F) << s
        if not (b & 0x80): break
        s += 7
    return r, pos

def _parse(data):
    f = {}; pos = 0
    while pos < len(data):
        try: k, pos = _rv(data, pos)
        except: break
        fn, wt = k >> 3, k & 7
        try:
            if wt == 0: v, pos = _rv(data, pos)
            elif wt == 2:
                ln, pos = _rv(data, pos); v = data[pos:pos+ln]; pos += ln
            elif wt == 5: v = data[pos:pos+4]; pos += 4
            elif wt == 1: v = data[pos:pos+8]; pos += 8
            else: break
        except: break
        f.setdefault(fn, []).append(v)
    return f

def _enc(p: bytes) -> bytes:
    pl = 16 - (len(p) % 16)
    return AES.new(K, AES.MODE_CBC, V).encrypt(p + bytes([pl]) * pl)

def _dec(c: bytes) -> bytes:
    d = AES.new(K, AES.MODE_CBC, V).decrypt(c)
    pl = d[-1]
    return d[:-pl] if 1 <= pl <= 16 else d

# ---------- JWT عبر API خارجي ----------
def fetch_jwt_from_api(uid: str, password: str):
    try:
        r = requests.get(JWT_API, params={"uid": uid, "password": password},
                         timeout=20, verify=False)
    except Exception as e:
        return {"ok": False, "error": f"jwt api: {e}"}
    if r.status_code != 200:
        return {"ok": False, "error": f"jwt api status {r.status_code}"}
    try:
        data = r.json()
    except Exception:
        return {"ok": False, "error": "jwt api: bad json", "raw": r.text[:200]}

    jwt = (data.get("jwt") or data.get("token") or data.get("access_token")
           or (data.get("data") or {}).get("jwt")
           or (data.get("data") or {}).get("token"))
    if not jwt:
        return {"ok": False, "error": "jwt not found", "raw": data}

    name = (data.get("name") or data.get("nickname") or data.get("account_name")
            or (data.get("data") or {}).get("name")
            or (data.get("data") or {}).get("nickname"))
    region = (data.get("region") or data.get("lock_region")
              or (data.get("data") or {}).get("region")
              or (data.get("data") or {}).get("lock_region"))

    return {"ok": True, "jwt": jwt, "name": name, "region": region}

# ---------- خطة بديلة محلية ----------
def oauth_guest(uid: str, pwd: str):
    H = {"User-Agent": "GarenaMSDK/4.0.19P4(G011A ;Android 9;en;US;)",
         "Content-Type": "application/x-www-form-urlencoded"}
    try:
        r = requests.post("https://100067.connect.garena.com/oauth/guest/token/grant",
                          headers=H, data={"uid": uid, "password": pwd,
                                           "response_type": "token",
                                           "client_type": "2",
                                           "client_id": CLIENT_ID},
                          verify=False, timeout=15)
    except Exception as e:
        return {"ok": False, "error": f"oauth: {e}"}
    if r.status_code != 200:
        return {"ok": False, "error": f"oauth status {r.status_code}"}
    try: j = r.json()
    except: return {"ok": False, "error": "oauth: bad json"}
    if "access_token" not in j or "open_id" not in j:
        return {"ok": False, "error": "oauth: missing fields"}
    return {"ok": True, "access_token": j["access_token"], "open_id": j["open_id"]}

def major_login(access_token: str, open_id: str):
    P = {
        3: time.strftime("%Y-%m-%d %H:%M:%S"), 4: "free fire", 5: 1, 7: "1.132.9",
        8: "Android OS 14 / API-34 (UP1A.231005.007/V816.0.15.0.UNQMIXM)",
        9: "Handheld", 10: "Grameenphone", 11: "CarrierDataNetwork",
        12: 1666, 13: 750, 14: "352", 15: "ARM64 FP ASIMD AES | 2400 | 8",
        16: 5563, 17: "Mali-G57 MC2",
        18: "OpenGL ES 3.2 v1.r32p1-01eac0.0a0b917d9265b4c01be9925306306139",
        19: "Google|9cc73f7a-91f6-40f6-87ec-5b67e597eb8c", 20: "59.152.5.188",
        21: "en", 22: open_id, 23: "8", 24: "Handheld", 25: "Xiaomi 2312DRAABI",
        26: "BD", 29: access_token, 30: 1, 41: "Grameenphone", 42: "Cellular",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 109685, 61: 58294, 62: 797, 63: 18000, 64: 58818, 65: 109685,
        66: 58818, 67: 109685, 73: 2,
        74: "/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/lib/arm64",
        76: 1,
        77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/base.apk",
        78: 3, 79: 2, 81: "64", 83: "2019121229", 85: 3, 86: "OpenGLES2",
        87: 4095, 88: 8,
        89: b"FwQVTgUPX1UaUllDDwcWCRBpWAUOUgsvA1snWlBaO1kFYg==",
        90: "Dhaka", 91: "C", 92: 8043, 93: "android",
        94: "KqsHT4XbSZhqerDNUhjbS3DxG/4+I62zQU2tZFJN91kBUICAlZ5yujshLKvjlk/KiShfKfis8EeB1PMhFHIodWPncZC4fCHYF3TcTwNj95aWY/S3",
        95: 111207, 96: '{"cur_rate":[60,90,120],"support_etc2":false}',
        97: 1, 98: 1, 99: "4", 100: "4", 102: "GQ]        e", 103: 1,
        104: 45174, 105: 1,
        106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|a4332cb1c1a84e51dd77441e4856ed5a",
        107: "1.9393e7b8e53e8aeb",
    }
    H = {"User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
         "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
         "X-GA-SV": str(int(time.time())), "Authorization": "Bearer ",
         "X-GA": "v1 1", "ReleaseVersion": "OB55",
         "Content-Type": "application/x-www-form-urlencoded",
         "X-Unity-Version": "2018.4.12f1"}
    try:
        r = requests.post(f"{BASE_LOGIN}/MajorLogin", headers=H,
                          data=_enc(_pb(P)), verify=False, timeout=20)
    except Exception as e:
        return {"ok": False, "error": f"login: {e}"}
    if r.status_code not in (200, 201) or not r.content:
        return {"ok": False, "error": f"login status {r.status_code}"}
    body = r.content
    for cand in (body, body[64:] if len(body) > 64 else b"", _dec(body)):
        try:
            f = _parse(cand)
            j = f.get(8, [None])[0]
            if isinstance(j, bytes):
                return {"ok": True, "jwt": j.decode()}
        except Exception:
            pass
    return {"ok": False, "error": "login: jwt not found"}

def login_guest(uid: str, password: str):
    res = fetch_jwt_from_api(uid, password)
    if res["ok"]:
        return res
    o = oauth_guest(uid, password)
    if not o["ok"]:
        return {"ok": False,
                "error": f"API: {res.get('error')} | local: {o.get('error')}"}
    return major_login(o["access_token"], o["open_id"])

# ---------- جلب معلومات اللاعب ----------
def fetch_player_name(uid: int):
    try:
        r = requests.get(INFO_API, params={"uid": uid}, timeout=15, verify=False)
    except Exception as e:
        return {"ok": False, "uid": uid, "error": f"info api: {e}"}
    if r.status_code != 200:
        return {"ok": False, "uid": uid, "error": f"info api status {r.status_code}"}
    try:
        data = r.json()
    except Exception:
        return {"ok": False, "uid": uid, "error": "info api: bad json",
                "raw": r.text[:200]}
    name = (data.get("name") or data.get("nickname") or data.get("username")
            or (data.get("data") or {}).get("name")
            or (data.get("data") or {}).get("nickname")
            or (data.get("basicInfo") or {}).get("nickname"))
    region = (data.get("region") or data.get("lock_region")
              or (data.get("data") or {}).get("region")
              or (data.get("basicInfo") or {}).get("region"))
    if not name:
        return {"ok": False, "uid": uid, "error": "name not found", "raw": data}
    return {"ok": True, "uid": uid, "name": name, "region": region}

# ---------- عمليات اللاعب ----------
def _post(path: str, payload: bytes, jwt: str, timeout=15):
    H = {"Expect": "100-continue", "Authorization": f"Bearer {jwt}",
         "X-Unity-Version": "2018.4.11f1", "X-GA": "v1 1",
         "ReleaseVersion": "OB55",
         "Content-Type": "application/x-www-form-urlencoded",
         "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 11; SM-A305F Build/RP1A.200720.012)",
         "Host": "clientbp.ppmainecoonghj.com",
         "Connection": "Keep-Alive", "Accept-Encoding": "gzip"}
    try:
        r = requests.post(f"{BASE_CLIENT}/{path}", headers=H,
                          data=_enc(payload), verify=False, timeout=timeout)
        return {"ok": r.status_code == 200, "status": r.status_code,
                "body": _decode_body(r.content)}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def _decode_body(content: bytes):
    if not content: return ""
    try:
        t = content.decode("utf-8").strip()
        if t: return t
    except: pass
    try:
        f = _parse(_dec(content))
        return {k: [(v.decode(errors="replace") if isinstance(v, bytes) else v) for v in vs]
                for k, vs in f.items()}
    except: pass
    return content.hex()[:120]

# ---------- Models ----------
class LoginReq(BaseModel):
    uid: str
    password: str

class BioReq(BaseModel):
    jwt: str
    bio: str

class FriendReq(BaseModel):
    jwt: str
    target_uid: int
    action: str

class NameReq(BaseModel):
    uid: int

# ---------- Endpoints ----------
@app.post("/api/login")
def api_login(r: LoginReq):
    res = login_guest(r.uid, r.password)
    if not res.get("ok"):
        return res

    # إذا لم يُرجع JWT الاسم أو Region، نحاول من INFO API
    if not res.get("name") or not res.get("region"):
        info = fetch_player_name(int(r.uid))
        if info.get("ok"):
            if not res.get("name"):
                res["name"] = info.get("name")
            if not res.get("region"):
                res["region"] = info.get("region")
    return res

@app.post("/api/token")
def api_token(r: LoginReq):
    return fetch_jwt_from_api(r.uid, r.password)

@app.post("/api/bio")
def api_bio(r: BioReq):
    bio = r.bio.strip()
    if not bio: return {"ok": False, "error": "البايو فارغ"}
    if len(bio.encode()) >= 180:
        return {"ok": False, "error": "البايو طويل جداً (180 بايت)"}
    return _post("UpdateSocialBasicInfo", _pb({2: 17, 8: bio, 9: 1}), r.jwt)

@app.post("/api/friend")
def api_friend(r: FriendReq):
    try:
        uid = int(r.target_uid)
    except Exception:
        return {"ok": False, "error": "UID غير صالح"}

    if r.action == "add":
        raw = b"\x08" + _vr(uid) + b"\x18\x01\x20\x08"
        res = _post("RequestAddingFriend", raw, r.jwt)
    elif r.action == "remove":
        raw = b"\x08" + _vr(uid) + b"\x10\x01"
        res = _post("RemoveFriend", raw, r.jwt)
    else:
        return {"ok": False, "error": "action must be add|remove"}

    if res.get("ok"):
        info = fetch_player_name(uid)
        res["name"] = info.get("name") if info.get("ok") else None
        res["region"] = info.get("region") if info.get("ok") else None
        res["target_uid"] = uid
    return res

@app.post("/api/name")
def api_name(r: NameReq):
    return fetch_player_name(r.uid)

@app.get("/")
def home():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))