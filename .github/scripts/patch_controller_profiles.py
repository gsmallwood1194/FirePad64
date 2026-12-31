#!/usr/bin/env python3
"""Patch FirePad64 with N64, SNES, and NES phone-controller profiles.

This patch is applied to the unpacked source archive by the Android build workflow.
It intentionally keeps the existing N64 control IDs and saved touch points intact.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("unpack/FirePad64-iPhoneOnly/FireTV")
main = root / "app/src/main"
html_path = main / "assets/controller/index.html"
js_path = main / "assets/controller/app.js"
css_path = main / "assets/controller/styles.css"
server_path = main / "java/com/firepad64/receiver/ControllerServer.kt"
touchmap_path = main / "java/com/firepad64/receiver/TouchMap.kt"

def replace_once(path: Path, old: str, new: str, label: str):
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one match in {path}, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

# ---------------- HTML: profile selector and two additional controller layouts ----------------
replace_once(
    html_path,
    '''      <div class="connection"><span id="connection-dot" class="dot"></span><span id="connection-text">Connecting…</span></div>
      <button id="settings-open" class="icon-button" aria-label="Settings">⚙</button>''',
    '''      <div class="connection"><span id="connection-dot" class="dot"></span><span id="connection-text">Connecting…</span></div>
      <label class="sr-only" for="profile-select">Controller profile</label>
      <select id="profile-select" class="profile-select" aria-label="Controller profile">
        <option value="n64">N64</option>
        <option value="snes">SNES</option>
        <option value="nes">NES</option>
      </select>
      <button id="settings-open" class="icon-button" aria-label="Settings">⚙</button>''',
    "Add controller profile selector"
)

replace_once(
    html_path,
    '<section id="controller" class="controller" aria-label="Nintendo 64 controller">',
    '<section id="controller" class="controller profile-controller" data-profile-panel="n64" aria-label="Nintendo 64 controller">',
    "Mark N64 controller profile"
)

extra_panels = '''    <section id="controller-snes" class="controller profile-controller hidden" data-profile-panel="snes" aria-label="Super Nintendo controller">
      <div class="shoulders">
        <button class="shoulder" data-control="SNES_L">L</button>
        <button class="shoulder" data-control="SNES_R">R</button>
      </div>
      <div class="play-area">
        <div class="left-side">
          <div class="stick-label">DIRECTION PAD</div>
          <div class="snes-dpad">
            <span></span><button class="dpad-key dpad-up" data-control="SNES_D_UP">▲</button><span></span>
            <button class="dpad-key dpad-left" data-control="SNES_D_LEFT">◀</button><span class="dpad-center"></span><button class="dpad-key dpad-right" data-control="SNES_D_RIGHT">▶</button>
            <span></span><button class="dpad-key dpad-down" data-control="SNES_D_DOWN">▼</button><span></span>
          </div>
        </div>
        <div class="right-side">
          <div class="stick-label">FACE BUTTONS</div>
          <div class="snes-face-grid">
            <span></span><button class="snes-face snes-x" data-control="SNES_X">X</button><span></span>
            <button class="snes-face snes-y" data-control="SNES_Y">Y</button><span></span><button class="snes-face snes-a" data-control="SNES_A">A</button>
            <span></span><button class="snes-face snes-b" data-control="SNES_B">B</button><span></span>
          </div>
          <div class="system-buttons">
            <button class="system-button" data-control="SNES_SELECT">SELECT</button>
            <button class="system-button" data-control="SNES_START">START</button>
          </div>
        </div>
      </div>
      <footer class="controller-footer">
        <span>SUPER NINTENDO · HOLD BUTTONS TO PRESS</span>
        <button id="release-all-snes" class="release-button">RELEASE ALL</button>
      </footer>
    </section>

    <section id="controller-nes" class="controller profile-controller hidden" data-profile-panel="nes" aria-label="Nintendo Entertainment System controller">
      <div class="play-area">
        <div class="left-side">
          <div class="stick-label">DIRECTION PAD</div>
          <div class="snes-dpad">
            <span></span><button class="dpad-key dpad-up" data-control="NES_D_UP">▲</button><span></span>
            <button class="dpad-key dpad-left" data-control="NES_D_LEFT">◀</button><span class="dpad-center"></span><button class="dpad-key dpad-right" data-control="NES_D_RIGHT">▶</button>
            <span></span><button class="dpad-key dpad-down" data-control="NES_D_DOWN">▼</button><span></span>
          </div>
        </div>
        <div class="right-side">
          <div class="stick-label">ACTION BUTTONS</div>
          <div class="nes-face-row">
            <button class="nes-face nes-b" data-control="NES_B">B</button>
            <button class="nes-face nes-a" data-control="NES_A">A</button>
          </div>
          <div class="system-buttons">
            <button class="system-button" data-control="NES_SELECT">SELECT</button>
            <button class="system-button" data-control="NES_START">START</button>
          </div>
        </div>
      </div>
      <footer class="controller-footer">
        <span>NINTENDO · HOLD BUTTONS TO PRESS</span>
        <button id="release-all-nes" class="release-button">RELEASE ALL</button>
      </footer>
    </section>

'''
replace_once(
    html_path,
    '    <section id="settings-panel" class="settings-panel hidden">',
    extra_panels + '    <section id="settings-panel" class="settings-panel hidden">',
    "Add SNES and NES controller layouts"
)

replace_once(
    html_path,
    '<p class="hint">FirePad sends local Wi-Fi touch commands to your Fire TV receiver. Keep both devices on the same Wi-Fi network.</p>',
    '<p class="hint">Choose N64, SNES, or NES from the profile selector. Each profile sends its own button identities and has its own touch calibration points.</p>',
    "Update profile help text"
)

replace_once(
    html_path,
    '''          <option value="D_UP">D-pad Up</option><option value="D_DOWN">D-pad Down</option><option value="D_LEFT">D-pad Left</option><option value="D_RIGHT">D-pad Right</option>
        </select>''',
    '''          <option value="D_UP">N64 D-pad Up</option><option value="D_DOWN">N64 D-pad Down</option><option value="D_LEFT">N64 D-pad Left</option><option value="D_RIGHT">N64 D-pad Right</option>
          <optgroup label="SNES">
            <option value="SNES_A">SNES A</option><option value="SNES_B">SNES B</option><option value="SNES_X">SNES X</option><option value="SNES_Y">SNES Y</option>
            <option value="SNES_L">SNES L</option><option value="SNES_R">SNES R</option><option value="SNES_START">SNES Start</option><option value="SNES_SELECT">SNES Select</option>
            <option value="SNES_D_UP">SNES D-pad Up</option><option value="SNES_D_DOWN">SNES D-pad Down</option><option value="SNES_D_LEFT">SNES D-pad Left</option><option value="SNES_D_RIGHT">SNES D-pad Right</option>
          </optgroup>
          <optgroup label="NES">
            <option value="NES_A">NES A</option><option value="NES_B">NES B</option><option value="NES_START">NES Start</option><option value="NES_SELECT">NES Select</option>
            <option value="NES_D_UP">NES D-pad Up</option><option value="NES_D_DOWN">NES D-pad Down</option><option value="NES_D_LEFT">NES D-pad Left</option><option value="NES_D_RIGHT">NES D-pad Right</option>
          </optgroup>
        </select>''',
    "Add SNES and NES calibration choices"
)

# ---------------- JavaScript: controls, maps, profile persistence ----------------
replace_once(
    js_path,
    "  const CONTROL_NAMES = ['A','B','Z','L','R','START','C_UP','C_DOWN','C_LEFT','C_RIGHT','D_UP','D_DOWN','D_LEFT','D_RIGHT'];",
    """  const CONTROL_NAMES = [
    'A','B','Z','L','R','START','C_UP','C_DOWN','C_LEFT','C_RIGHT','D_UP','D_DOWN','D_LEFT','D_RIGHT',
    'SNES_A','SNES_B','SNES_X','SNES_Y','SNES_L','SNES_R','SNES_START','SNES_SELECT',
    'SNES_D_UP','SNES_D_DOWN','SNES_D_LEFT','SNES_D_RIGHT',
    'NES_A','NES_B','NES_START','NES_SELECT','NES_D_UP','NES_D_DOWN','NES_D_LEFT','NES_D_RIGHT'
  ];""",
    "Extend accepted phone controls"
)

replace_once(
    js_path,
    '''  const DEFAULT_MAP = {
    A:[.86,.78], B:[.77,.86], Z:[.66,.92], L:[.12,.13], R:[.88,.13], START:[.50,.90],
    C_UP:[.91,.53], C_DOWN:[.91,.74], C_LEFT:[.83,.64], C_RIGHT:[.97,.64],
    D_UP:[.15,.57], D_DOWN:[.15,.83], D_LEFT:[.08,.70], D_RIGHT:[.22,.70]
  };
  const state = { buttons:new Set(), map:JSON.parse(JSON.stringify(DEFAULT_MAP)), socket:null, paired:false, retry:null };''',
    '''  const DEFAULT_MAP = {
    A:[.86,.78], B:[.77,.86], Z:[.66,.92], L:[.12,.13], R:[.88,.13], START:[.50,.90],
    C_UP:[.91,.53], C_DOWN:[.91,.74], C_LEFT:[.83,.64], C_RIGHT:[.97,.64],
    D_UP:[.15,.57], D_DOWN:[.15,.83], D_LEFT:[.08,.70], D_RIGHT:[.22,.70],
    SNES_A:[.87,.76], SNES_B:[.78,.84], SNES_X:[.78,.65], SNES_Y:[.68,.75],
    SNES_L:[.12,.14], SNES_R:[.88,.14], SNES_START:[.59,.91], SNES_SELECT:[.41,.91],
    SNES_D_UP:[.16,.62], SNES_D_DOWN:[.16,.82], SNES_D_LEFT:[.08,.72], SNES_D_RIGHT:[.24,.72],
    NES_A:[.86,.76], NES_B:[.75,.84], NES_START:[.59,.91], NES_SELECT:[.41,.91],
    NES_D_UP:[.16,.62], NES_D_DOWN:[.16,.82], NES_D_LEFT:[.08,.72], NES_D_RIGHT:[.24,.72]
  };
  const state = { buttons:new Set(), map:JSON.parse(JSON.stringify(DEFAULT_MAP)), socket:null, paired:false, retry:null, profile:'n64' };''',
    "Add independent profile touch maps"
)

replace_once(
    js_path,
    '''  const drawPressed = () => {
    document.querySelectorAll('[data-control]').forEach(button => button.classList.toggle('pressed', state.buttons.has(button.dataset.control)));
  };''',
    '''  const drawPressed = () => {
    document.querySelectorAll('[data-control]').forEach(button => button.classList.toggle('pressed', state.buttons.has(button.dataset.control)));
  };
  const showProfile = profile => {
    const selected = ['n64','snes','nes'].includes(profile) ? profile : 'n64';
    state.profile = selected;
    document.querySelectorAll('[data-profile-panel]').forEach(panel => {
      panel.classList.toggle('hidden', panel.dataset.profilePanel !== selected);
    });
    $('profile-select').value = selected;
    localStorage.setItem('firepad64-profile', selected);
    if (state.buttons.size) {
      state.buttons.clear();
      drawPressed();
      sendState();
    }
  };
  $('profile-select').addEventListener('change', event => showProfile(event.target.value));''',
    "Implement profile switching"
)

replace_once(
    js_path,
    """  $('release-all').addEventListener('click',()=>{state.buttons.clear();releaseStick();drawPressed();sendState();});""",
    """  document.querySelectorAll('.release-button').forEach(button => {
    button.addEventListener('click',()=>{state.buttons.clear();releaseStick();drawPressed();sendState();});
  });""",
    "Make release-all work in every profile"
)

replace_once(
    js_path,
    '''  populateCalibration();
  openSocket();''',
    '''  showProfile(localStorage.getItem('firepad64-profile') || 'n64');
  populateCalibration();
  openSocket();''',
    "Restore selected controller profile"
)

# ---------------- CSS: dedicated responsive SNES and NES layouts ----------------
css = css_path.read_text(encoding="utf-8")
css_addition = """
/* FirePad64 selectable console profiles */
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.profile-select{width:auto;min-width:72px;max-width:112px;padding:7px 8px;border-radius:9px;background:#0e1726;border:1px solid var(--line);color:var(--ink);font-size:11px;font-weight:800}
.controller.hidden{display:none!important}
.snes-dpad{width:min(40vw,190px);height:min(40vw,190px);max-width:34vh;max-height:34vh;min-width:125px;min-height:125px;display:grid;grid-template-columns:1fr 1fr 1fr;grid-template-rows:1fr 1fr 1fr;gap:4px;align-items:stretch}
.dpad-key{background:linear-gradient(145deg,#48566b,#253247);border:1px solid #77869c66;color:#f4f6fa;font-weight:1000;font-size:clamp(17px,5vw,26px);box-shadow:inset 0 -4px #111927,0 4px 8px #0006}
.dpad-up{grid-column:2;grid-row:1;border-radius:11px 11px 5px 5px}
.dpad-left{grid-column:1;grid-row:2;border-radius:11px 5px 5px 11px}
.dpad-center{grid-column:2;grid-row:2;background:#28364a;border-radius:4px}
.dpad-right{grid-column:3;grid-row:2;border-radius:5px 11px 11px 5px}
.dpad-down{grid-column:2;grid-row:3;border-radius:5px 5px 11px 11px}
.snes-face-grid{height:min(43vw,200px);width:min(43vw,200px);max-height:35vh;max-width:35vh;min-width:130px;min-height:130px;display:grid;grid-template-columns:1fr 1fr 1fr;grid-template-rows:1fr 1fr 1fr;gap:5px;align-items:stretch}
.snes-face,.nes-face{border:2px solid #ffffff35;border-radius:50%;font-size:clamp(17px,5vw,27px);font-weight:1000;color:white;box-shadow:inset 0 -5px #0004,0 5px 9px #0007}
.snes-x{grid-column:2;grid-row:1;background:linear-gradient(145deg,#668bd8,#34599f)}
.snes-y{grid-column:1;grid-row:2;background:linear-gradient(145deg,#d4b24f,#9a7622)}
.snes-a{grid-column:3;grid-row:2;background:linear-gradient(145deg,#df6c67,#a92f38)}
.snes-b{grid-column:2;grid-row:3;background:linear-gradient(145deg,#55b981,#238356)}
.system-buttons{display:flex;justify-content:center;gap:10px;width:100%}
.system-button{min-width:78px;padding:9px 13px;border-radius:18px;background:#3a465a;color:#eef2f7;font-size:10px;font-weight:900;letter-spacing:.7px;box-shadow:inset 0 -3px #1b2432}
.nes-face-row{display:flex;justify-content:center;align-items:center;gap:clamp(16px,5vw,30px);width:100%;min-height:130px}
.nes-face{height:clamp(66px,16vw,90px);width:clamp(66px,16vw,90px)}
.nes-b{background:linear-gradient(145deg,#55b981,#238356)}
.nes-a{background:linear-gradient(145deg,#df6c67,#a92f38)}
@media (orientation:landscape){.snes-dpad{width:min(29vh,170px);height:min(29vh,170px)}.snes-face-grid{width:min(31vh,180px);height:min(31vh,180px)}.nes-face-row{min-height:90px}.nes-face{height:min(13vh,72px);width:min(13vh,72px)}.profile-select{font-size:10px;min-width:66px}}
"""
if "FirePad64 selectable console profiles" not in css:
    css_path.write_text(css.rstrip() + "\n" + css_addition, encoding="utf-8")

# ---------------- Android receiver: accept and calibrate new profile controls ----------------
replace_once(
    server_path,
    '''            "A", "B", "Z", "L", "R", "START", "C_UP", "C_DOWN", "C_LEFT", "C_RIGHT",
            "D_UP", "D_DOWN", "D_LEFT", "D_RIGHT"''',
    '''            "A", "B", "Z", "L", "R", "START", "C_UP", "C_DOWN", "C_LEFT", "C_RIGHT",
            "D_UP", "D_DOWN", "D_LEFT", "D_RIGHT",
            "SNES_A", "SNES_B", "SNES_X", "SNES_Y", "SNES_L", "SNES_R", "SNES_START", "SNES_SELECT",
            "SNES_D_UP", "SNES_D_DOWN", "SNES_D_LEFT", "SNES_D_RIGHT",
            "NES_A", "NES_B", "NES_START", "NES_SELECT", "NES_D_UP", "NES_D_DOWN", "NES_D_LEFT", "NES_D_RIGHT"''',
    "Allow SNES and NES commands through WebSocket receiver"
)

replace_once(
    touchmap_path,
    '''        "D_RIGHT" to TouchPoint(.22f, .70f)
    )''',
    '''        "D_RIGHT" to TouchPoint(.22f, .70f),
        // Independent SNES RetroPad touch points; tune in the phone's calibration panel if needed.
        "SNES_A" to TouchPoint(.87f, .76f),
        "SNES_B" to TouchPoint(.78f, .84f),
        "SNES_X" to TouchPoint(.78f, .65f),
        "SNES_Y" to TouchPoint(.68f, .75f),
        "SNES_L" to TouchPoint(.12f, .14f),
        "SNES_R" to TouchPoint(.88f, .14f),
        "SNES_START" to TouchPoint(.59f, .91f),
        "SNES_SELECT" to TouchPoint(.41f, .91f),
        "SNES_D_UP" to TouchPoint(.16f, .62f),
        "SNES_D_DOWN" to TouchPoint(.16f, .82f),
        "SNES_D_LEFT" to TouchPoint(.08f, .72f),
        "SNES_D_RIGHT" to TouchPoint(.24f, .72f),
        // Independent NES touch points.
        "NES_A" to TouchPoint(.86f, .76f),
        "NES_B" to TouchPoint(.75f, .84f),
        "NES_START" to TouchPoint(.59f, .91f),
        "NES_SELECT" to TouchPoint(.41f, .91f),
        "NES_D_UP" to TouchPoint(.16f, .62f),
        "NES_D_DOWN" to TouchPoint(.16f, .82f),
        "NES_D_LEFT" to TouchPoint(.08f, .72f),
        "NES_D_RIGHT" to TouchPoint(.24f, .72f)
    )''',
    "Add separate SNES and NES touch coordinate defaults"
)

print("Applied FirePad64 N64/SNES/NES controller profiles.")
