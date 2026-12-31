#!/usr/bin/env python3
"""Patch FirePad64 with direct RetroArch Network RetroPad, button remapping and four ports."""
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("unpack/FirePad64-iPhoneOnly/FireTV")
main = root / "app/src/main"
html_path = main / "assets/controller/index.html"
js_path = main / "assets/controller/app.js"
css_path = main / "assets/controller/styles.css"
server_path = main / "java/com/firepad64/receiver/ControllerServer.kt"
bridge_path = main / "java/com/firepad64/receiver/InputBridge.kt"
remote_path = main / "java/com/firepad64/receiver/RemoteRetroPad.kt"

def replace_once(path: Path, old: str, new: str, label: str):
    content = path.read_text(encoding="utf-8")
    count = content.count(old)
    if count != 1:
        raise SystemExit("{}: expected exactly one match in {}, found {}".format(label, path, count))
    path.write_text(content.replace(old, new, 1), encoding="utf-8")

# ---------------- iPhone UI: player selector and command mapper ----------------
replace_once(
    html_path,
    '''      <select id="profile-select" class="profile-select" aria-label="Controller profile">
        <option value="n64">N64</option>
        <option value="snes">SNES</option>
        <option value="nes">NES</option>
      </select>
      <button id="settings-open" class="icon-button" aria-label="Settings">⚙</button>''',
    '''      <select id="profile-select" class="profile-select" aria-label="Controller profile">
        <option value="n64">N64</option>
        <option value="snes">SNES</option>
        <option value="nes">NES</option>
      </select>
      <select id="player-port" class="profile-select player-port-select" aria-label="RetroArch player port">
        <option value="1">P1</option><option value="2">P2</option><option value="3">P3</option><option value="4">P4</option>
      </select>
      <button id="controller-reconnect" class="icon-button reconnect-button" aria-label="Reconnect controller" title="Reconnect controller">↻</button>
      <button id="settings-open" class="icon-button" aria-label="Settings">⚙</button>''',
    "Add RetroArch player selector"
)

replace_once(
    html_path,
    '''        <p>The left stick is currently an 8-way digital pad. This is compatible with RetroArch's touch D-pad overlay, but it is not true analog N64 movement.</p>
        <ol>
          <li>Open RetroArch on the Fire Stick.</li>
          <li>Go to Settings → On-Screen Display → On-Screen Overlay.</li>
          <li>Enable the overlay and leave its controls visible in-game.</li>
          <li>Return here and calibrate the touch points to match the overlay on your TV.</li>
        </ol>''',
    '''        <p>Network RetroPad sends real RetroPad button and analog-stick states directly to RetroArch. It does not depend on the position of the on-screen overlay.</p>
        <ol>
          <li>If needed, open Settings → User Interface and enable Show Advanced Settings.</li>
          <li>Open Settings → Network and turn on Network RetroPad.</li>
          <li>Open Network Remote Users and enable User 1, User 2, User 3, and/or User 4. Set Network RetroPad Port to 55400.</li>
          <li>Leave Network RetroPad: First Sender Only off for easier reconnects.</li>
          <li>On each iPhone, choose its matching player port in the top bar: P1 is User 1, P2 is User 2, and so on.</li>
        </ol>''',
    "Explain RetroArch Network RetroPad configuration"
)

replace_once(
    html_path,
    '''      <div class="setup-card calibration">''',
    '''      <div class="setup-card input-method-card">
        <div class="setup-title">INPUT METHOD</div>
        <label for="input-mode">How FirePad sends controls</label>
        <select id="input-mode" class="wide-select">
          <option value="network">RetroArch Network RetroPad (recommended)</option>
          <option value="touch">Touch Overlay (legacy, Player 1 only)</option>
        </select>
        <p class="microcopy">Network RetroPad supports player ports 1–4 and direct RetroPad button mappings. Legacy touch mode taps the visible RetroArch overlay and only targets Player 1.</p>
      </div>
      <div class="setup-card mapping-card">
        <div class="setup-title">RETROPAD BUTTON MAPPING</div>
        <p class="microcopy">Choose which RetroArch command each button on this iPhone sends. Changes are saved on this iPhone and applied immediately.</p>
        <div id="mapping-list" class="mapping-list"></div>
        <button id="reset-bindings" class="text-button">Restore this profile's default mappings</button>
      </div>
      <div id="legacy-calibration" class="setup-card calibration hidden">''',
    "Add input mode and button mapping editor"
)

replace_once(
    html_path,
    '''      <p class="hint">Choose N64, SNES, or NES from the profile selector. Each profile sends its own button identities and has its own touch calibration points.</p>''',
    '''      <p class="hint">Choose a controller layout, assign this iPhone to RetroArch Player 1–4, and customize exactly what each on-screen button sends.</p>''',
    "Update setup hint"
)

# ---------------- iPhone JavaScript: button bindings, port, analog stick ----------------
replace_once(
    js_path,
    '''  const state = { buttons:new Set(), map:JSON.parse(JSON.stringify(DEFAULT_MAP)), socket:null, paired:false, retry:null, profile:'n64' };''',
    '''  const DEFAULT_BINDINGS = {
    A:'a', B:'b', Z:'l2', L:'l', R:'r', START:'start',
    C_UP:'right_y_neg', C_DOWN:'right_y_pos', C_LEFT:'right_x_neg', C_RIGHT:'right_x_pos',
    D_UP:'up', D_DOWN:'down', D_LEFT:'left', D_RIGHT:'right',
    SNES_A:'a', SNES_B:'b', SNES_X:'x', SNES_Y:'y',
    SNES_L:'l', SNES_R:'r', SNES_START:'start', SNES_SELECT:'select',
    SNES_D_UP:'up', SNES_D_DOWN:'down', SNES_D_LEFT:'left', SNES_D_RIGHT:'right',
    NES_A:'a', NES_B:'b', NES_START:'start', NES_SELECT:'select',
    NES_D_UP:'up', NES_D_DOWN:'down', NES_D_LEFT:'left', NES_D_RIGHT:'right'
  };
  const CONTROL_LABELS = {
    A:'A button', B:'B button', Z:'Z trigger', L:'L shoulder', R:'R shoulder', START:'Start',
    C_UP:'C Up', C_DOWN:'C Down', C_LEFT:'C Left', C_RIGHT:'C Right',
    D_UP:'D-pad Up', D_DOWN:'D-pad Down', D_LEFT:'D-pad Left', D_RIGHT:'D-pad Right',
    SNES_A:'SNES A', SNES_B:'SNES B', SNES_X:'SNES X', SNES_Y:'SNES Y',
    SNES_L:'SNES L', SNES_R:'SNES R', SNES_START:'SNES Start', SNES_SELECT:'SNES Select',
    SNES_D_UP:'SNES D-pad Up', SNES_D_DOWN:'SNES D-pad Down', SNES_D_LEFT:'SNES D-pad Left', SNES_D_RIGHT:'SNES D-pad Right',
    NES_A:'NES A', NES_B:'NES B', NES_START:'NES Start', NES_SELECT:'NES Select',
    NES_D_UP:'NES D-pad Up', NES_D_DOWN:'NES D-pad Down', NES_D_LEFT:'NES D-pad Left', NES_D_RIGHT:'NES D-pad Right'
  };
  const PROFILE_CONTROLS = {
    n64:['A','B','Z','L','R','START','C_UP','C_DOWN','C_LEFT','C_RIGHT','D_UP','D_DOWN','D_LEFT','D_RIGHT'],
    snes:['SNES_A','SNES_B','SNES_X','SNES_Y','SNES_L','SNES_R','SNES_START','SNES_SELECT','SNES_D_UP','SNES_D_DOWN','SNES_D_LEFT','SNES_D_RIGHT'],
    nes:['NES_A','NES_B','NES_START','NES_SELECT','NES_D_UP','NES_D_DOWN','NES_D_LEFT','NES_D_RIGHT']
  };
  const ACTION_OPTIONS = [
    ['none','Unassigned'],
    ['a','RetroPad A'],['b','RetroPad B'],['x','RetroPad X'],['y','RetroPad Y'],
    ['start','Start'],['select','Select'],
    ['up','D-pad Up'],['down','D-pad Down'],['left','D-pad Left'],['right','D-pad Right'],
    ['l','L1 / Left shoulder'],['r','R1 / Right shoulder'],['l2','L2 / Left trigger'],['r2','R2 / Right trigger'],
    ['l3','L3 / Left stick click'],['r3','R3 / Right stick click'],
    ['left_x_neg','Left stick left'],['left_x_pos','Left stick right'],['left_y_neg','Left stick up'],['left_y_pos','Left stick down'],
    ['right_x_neg','Right stick left'],['right_x_pos','Right stick right'],['right_y_neg','Right stick up'],['right_y_pos','Right stick down']
  ];
  const loadBindings = () => {
    try { return {...DEFAULT_BINDINGS,...JSON.parse(localStorage.getItem('firepad64-bindings') || '{}')}; }
    catch (_) { return {...DEFAULT_BINDINGS}; }
  };
  const state = {
    buttons:new Set(), map:JSON.parse(JSON.stringify(DEFAULT_MAP)), socket:null, paired:false, retry:null, profile:'n64',
    mapping:loadBindings(),
    playerPort:Math.max(1,Math.min(4,Number(localStorage.getItem('firepad64-player-port') || 1) || 1)),
    inputMode:localStorage.getItem('firepad64-input-mode') === 'touch' ? 'touch' : 'network',
    analog:{x:0,y:0}
  };''',
    "Add mapping definitions and local preferences"
)

replace_once(
    js_path,
    '''  const sendState = () => send({type:'state', buttons:[...state.buttons]});''',
    '''  const sendState = () => send({
    type:'state',
    buttons:[...state.buttons],
    port:state.playerPort,
    mode:state.inputMode,
    mapping:state.mapping,
    analog:state.analog
  });''',
    "Send selected port, bindings and analog state"
)

replace_once(
    js_path,
    '''    $('profile-select').value = selected;
    localStorage.setItem('firepad64-profile', selected);''',
    '''    $('profile-select').value = selected;
    renderMappingEditor();
    localStorage.setItem('firepad64-profile', selected);''',
    "Render mappings when switching profiles"
)

replace_once(
    js_path,
    '''    const nx=dx/max, ny=dy/max, threshold=.24;''',
    '''    let nx=dx/max, ny=dy/max;''',
    "Make analog axes mutable for dead-zone processing"
)

replace_once(
    js_path,
    '''    const next = new Set();
    if (ny < -threshold) next.add('D_UP');
    if (ny > threshold) next.add('D_DOWN');
    if (nx < -threshold) next.add('D_LEFT');
    if (nx > threshold) next.add('D_RIGHT');
    ['D_UP','D_DOWN','D_LEFT','D_RIGHT'].forEach(name => {
      const had=state.buttons.has(name), has=next.has(name);
      if (had!==has) { if(has) state.buttons.add(name); else state.buttons.delete(name); }
    });
    drawPressed(); sendState();''',
    '''    const magnitude = Math.hypot(nx,ny);
    if (magnitude < .12) { nx=0; ny=0; }
    else {
      const adjusted = Math.min(1,(magnitude-.12)/.88) / magnitude;
      nx *= adjusted;
      ny *= adjusted;
    }
    state.analog = {x:nx,y:ny};
    sendState();''',
    "Send N64 analog stick values instead of digital directions"
)

replace_once(
    js_path,
    '''  function releaseStick(event){ if(stickPointer!==null && (!event || event.pointerId===stickPointer)){stickPointer=null;knob.style.transform='translate(0,0)';['D_UP','D_DOWN','D_LEFT','D_RIGHT'].forEach(n=>state.buttons.delete(n));drawPressed();sendState();} }''',
    '''  function releaseStick(event){ if(stickPointer!==null && (!event || event.pointerId===stickPointer)){stickPointer=null;knob.style.transform='translate(0,0)';state.analog={x:0,y:0};drawPressed();sendState();} }''',
    "Center analog stick on release"
)

replace_once(
    js_path,
    '''    button.addEventListener('click',()=>{state.buttons.clear();releaseStick();drawPressed();sendState();});''',
    '''    button.addEventListener('click',()=>{state.buttons.clear();state.analog={x:0,y:0};releaseStick();drawPressed();sendState();});''',
    "Release analog state from release-all"
)

replace_once(
    js_path,
    '''  window.addEventListener('blur',()=>{state.buttons.clear();drawPressed();sendState();});
  document.addEventListener('visibilitychange',()=>{if(document.hidden){state.buttons.clear();drawPressed();sendState();}});''',
    '''  window.addEventListener('blur',()=>{state.buttons.clear();state.analog={x:0,y:0};drawPressed();sendState();});
  document.addEventListener('visibilitychange',()=>{if(document.hidden){state.buttons.clear();state.analog={x:0,y:0};drawPressed();sendState();}});''',
    "Release analog input when phone page loses focus"
)

ui_script = '''  function saveBindings(){
    localStorage.setItem('firepad64-bindings',JSON.stringify(state.mapping));
  }
  function renderMappingEditor(){
    const root=$('mapping-list');
    if(!root) return;
    root.textContent='';
    (PROFILE_CONTROLS[state.profile] || PROFILE_CONTROLS.n64).forEach(control=>{
      const row=document.createElement('div');
      row.className='mapping-row';
      const label=document.createElement('span');
      label.textContent=CONTROL_LABELS[control] || control;
      const select=document.createElement('select');
      select.setAttribute('aria-label',(CONTROL_LABELS[control] || control)+' RetroPad command');
      ACTION_OPTIONS.forEach(item=>{
        const option=document.createElement('option');
        option.value=item[0];
        option.textContent=item[1];
        select.appendChild(option);
      });
      select.value=state.mapping[control] || 'none';
      select.addEventListener('change',()=>{
        state.mapping[control]=select.value;
        saveBindings();
        sendState();
      });
      row.appendChild(label);
      row.appendChild(select);
      root.appendChild(row);
    });
  }
  function applyInputMode(){
    const touchOption=$('input-mode').querySelector('option[value="touch"]');
    if(touchOption) touchOption.disabled=state.playerPort!==1;
    if(state.playerPort!==1 && state.inputMode==='touch'){
      state.inputMode='network';
      localStorage.setItem('firepad64-input-mode','network');
    }
    $('input-mode').value=state.inputMode;
    $('legacy-calibration').classList.toggle('hidden',state.inputMode!=='touch');
  }
  function reconnectController() {
    // Release everything before closing so RetroArch never retains a held input.
    state.buttons.clear();
    state.analog = {x:0,y:0};
    drawPressed();
    sendState();
    state.paired = false;
    if (state.retry) { clearTimeout(state.retry); state.retry = null; }
    const previous = state.socket;
    state.socket = null;
    if (previous) {
      // Suppress the old socket's close handler; this is an intentional reconnect.
      previous.onclose = null;
      previous.onerror = null;
      try { previous.close(1000, 'Manual reconnect'); } catch (_) {}
    }
    const status = $('connection-text');
    if (status) status.textContent = 'Reconnecting…';
    window.setTimeout(() => openSocket(), 250);
  }
  $('controller-reconnect').addEventListener('click', reconnectController);
  $('player-port').value=String(state.playerPort);
  $('player-port').addEventListener('change',()=>{
    state.playerPort=Math.max(1,Math.min(4,Number($('player-port').value)||1));
    localStorage.setItem('firepad64-player-port',String(state.playerPort));
    applyInputMode();
    state.buttons.clear();
    state.analog={x:0,y:0};
    drawPressed();
    sendState();
  });
  $('input-mode').value=state.inputMode;
  $('input-mode').addEventListener('change',()=>{
    state.inputMode=$('input-mode').value==='touch'?'touch':'network';
    localStorage.setItem('firepad64-input-mode',state.inputMode);
    state.buttons.clear();
    state.analog={x:0,y:0};
    drawPressed();
    applyInputMode();
    sendState();
  });
  $('reset-bindings').addEventListener('click',()=>{
    (PROFILE_CONTROLS[state.profile] || PROFILE_CONTROLS.n64).forEach(control=>{
      state.mapping[control]=DEFAULT_BINDINGS[control] || 'none';
    });
    saveBindings();
    renderMappingEditor();
    sendState();
  });
  renderMappingEditor();
  applyInputMode();
'''
replace_once(
    js_path,
    '''  showProfile(localStorage.getItem('firepad64-profile') || 'n64');
  populateCalibration();
  openSocket();''',
    '''  showProfile(localStorage.getItem('firepad64-profile') || 'n64');
''' + ui_script + '''  populateCalibration();
  openSocket();''',
    "Add mapping editor and player port controls"
)

# ---------------- CSS ----------------
css_addition = """
/* Direct RetroArch Network RetroPad mapping and four player ports */
.player-port-select{min-width:48px;max-width:58px;text-align:center;padding-left:5px;padding-right:5px}
.wide-select{width:100%;padding:11px 12px;border-radius:10px;background:#0e1726;border:1px solid var(--line);color:var(--ink);font-size:13px}
.mapping-list{display:flex;flex-direction:column;gap:7px;margin:12px 0}
.mapping-row{display:grid;grid-template-columns:minmax(92px,1fr) minmax(150px,1.2fr);align-items:center;gap:9px;padding:8px 9px;border:1px solid var(--line);border-radius:9px;background:#111b2b}
.mapping-row span{font-size:12px;font-weight:750;color:var(--ink)}
.mapping-row select{width:100%;min-width:0;padding:8px 7px;border-radius:7px;background:#0a1220;border:1px solid var(--line);color:var(--ink);font-size:12px}
.input-method-card .microcopy,.mapping-card .microcopy{margin-top:8px}
.reconnect-button{font-size:22px;font-weight:900;line-height:1;min-width:36px;padding:5px 8px;color:var(--ink)}
.reconnect-button:active{transform:rotate(90deg)}
@media(max-width:380px){.profile-select{min-width:64px}.player-port-select{min-width:44px;max-width:52px}.mapping-row{grid-template-columns:minmax(78px,.8fr) minmax(138px,1.2fr);gap:6px}.mapping-row span{font-size:11px}.mapping-row select{font-size:11px}}
"""
css = css_path.read_text(encoding="utf-8")
if "Direct RetroArch Network RetroPad mapping and four player ports" not in css:
    css_path.write_text(css.rstrip() + "\n" + css_addition, encoding="utf-8")

# ---------------- Android server: per-phone state, bindings and selected player ----------------
server = server_path.read_text(encoding="utf-8")
if "import java.util.UUID" not in server:
    server = server.replace("import java.security.SecureRandom\n", "import java.security.SecureRandom\nimport java.util.UUID\n", 1)
server = server.replace(
    "            private var authorized = false\n",
    "            private var authorized = false\n            private val clientId = UUID.randomUUID().toString()\n",
    1
)
old_state = '''                        "state" -> if (authorized) {
                            val active = linkedSetOf<String>()
                            val buttons = message.optJSONArray("buttons") ?: JSONArray()
                            for (i in 0 until buttons.length()) {
                                val name = buttons.optString(i)
                                if (name in CONTROL_NAMES) active.add(name)
                            }
                            InputBridge.update(active)
                        }'''
new_state = '''                        "state" -> if (authorized) {
                            val active = linkedSetOf<String>()
                            val buttons = message.optJSONArray("buttons") ?: JSONArray()
                            for (i in 0 until buttons.length()) {
                                val name = buttons.optString(i)
                                if (name in CONTROL_NAMES) active.add(name)
                            }
                            val user = (message.optInt("port", 1) - 1).coerceIn(0, 3)
                            val mode = if (message.optString("mode") == "touch") "touch" else "network"
                            val mappingJson = message.optJSONObject("mapping") ?: JSONObject()
                            val mapping = mutableMapOf<String, String>()
                            for (name in CONTROL_NAMES) {
                                val action = mappingJson.optString(name, "none")
                                if (action in RemoteRetroPad.ALLOWED_ACTIONS) mapping[name] = action
                            }
                            val analog = message.optJSONObject("analog") ?: JSONObject()
                            val analogX = analog.optDouble("x", 0.0).toFloat().coerceIn(-1f, 1f)
                            val analogY = analog.optDouble("y", 0.0).toFloat().coerceIn(-1f, 1f)
                            InputBridge.update(clientId, active, mapping, user, analogX, analogY, mode)
                        }'''
if server.count(old_state) != 1:
    raise SystemExit("Could not safely find the original WebSocket state handler (matches={})".format(server.count(old_state)))
server = server.replace(old_state, new_state, 1)
for _ in range(2):
    old_remove = "if (authorized) InputBridge.update(emptySet())"
    if old_remove not in server:
        raise SystemExit("Could not find both WebSocket cleanup calls")
    server = server.replace(old_remove, "if (authorized) InputBridge.remove(clientId)", 1)
server_path.write_text(server, encoding="utf-8")

# ---------------- Android input aggregation: one independent state per phone ----------------
bridge_path.write_text('''package com.firepad64.receiver

import java.util.concurrent.ConcurrentHashMap

/** Routes each authenticated phone to an independently selected RetroArch player. */
object InputBridge {
    private data class ClientInput(
        val buttons: Set<String>,
        val mapping: Map<String, String>,
        val user: Int,
        val analogX: Float,
        val analogY: Float,
        val mode: String
    )

    private val clients = ConcurrentHashMap<String, ClientInput>()
    @Volatile var service: FirePadAccessibilityService? = null

    fun update(
        clientId: String,
        buttons: Set<String>,
        mapping: Map<String, String>,
        user: Int,
        analogX: Float,
        analogY: Float,
        mode: String
    ) {
        val safeUser = user.coerceIn(0, 3)
        val safeMode = if (mode == "touch" && safeUser == 0) "touch" else "network"
        val previous = clients.put(
            clientId,
            ClientInput(buttons.toSet(), mapping.toMap(), safeUser, analogX, analogY, safeMode)
        )
        if (previous != null && previous.user != safeUser) recompute(previous.user)
        recompute(safeUser)
    }

    fun remove(clientId: String) {
        val previous = clients.remove(clientId) ?: return
        recompute(previous.user)
    }

    fun current(): Set<String> =
        clients.values
            .filter { it.user == 0 && it.mode == "touch" }
            .flatMap { it.buttons }
            .toSet()

    fun refresh() {
        service?.setButtons(current())
    }

    private fun recompute(user: Int) {
        val peers = clients.values.filter { it.user == user }
        val touchPeers = if (user == 0) peers.filter { it.mode == "touch" } else emptyList()
        if (user == 0) service?.setButtons(touchPeers.flatMap { it.buttons }.toSet())

        val networkPeers = if (touchPeers.isEmpty()) peers.filter { it.mode == "network" } else emptyList()
        val actions = linkedSetOf<String>()
        var analogX = 0f
        var analogY = 0f
        for (peer in networkPeers) {
            for (button in peer.buttons) {
                val action = peer.mapping[button] ?: "none"
                if (action != "none" && action in RemoteRetroPad.ALLOWED_ACTIONS) actions.add(action)
            }
            analogX += peer.analogX
            analogY += peer.analogY
        }
        RemoteRetroPad.updateActions(
            user,
            actions,
            analogX.coerceIn(-1f, 1f),
            analogY.coerceIn(-1f, 1f)
        )
    }
}
''', encoding="utf-8")

# ---------------- Network RetroPad UDP implementation ----------------
remote_path.write_text('''package com.firepad64.receiver

import android.util.Log
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/**
 * Sends the 20-byte Remote RetroPad protocol to RetroArch on localhost.
 * UDP destination 55400 + user selects the corresponding player port.
 */
object RemoteRetroPad {
    private const val TAG = "FirePad64RemotePad"
    private const val BASE_PORT = 55400
    private const val DEVICE_JOYPAD = 1
    private const val DEVICE_ANALOG = 5

    private data class InputKey(val device: Int, val index: Int, val id: Int)

    val ALLOWED_ACTIONS: Set<String> = setOf(
        "none", "a", "b", "x", "y", "start", "select", "up", "down", "left", "right",
        "l", "r", "l2", "r2", "l3", "r3",
        "left_x_neg", "left_x_pos", "left_y_neg", "left_y_pos",
        "right_x_neg", "right_x_pos", "right_y_neg", "right_y_pos"
    )

    private val buttonIds = mapOf(
        "b" to 0, "y" to 1, "select" to 2, "start" to 3,
        "up" to 4, "down" to 5, "left" to 6, "right" to 7,
        "a" to 8, "x" to 9, "l" to 10, "r" to 11,
        "l2" to 12, "r2" to 13, "l3" to 14, "r3" to 15
    )

    private val desiredStates = ConcurrentHashMap<Int, Map<InputKey, Int>>()
    private val lastSent = HashMap<Int, MutableMap<InputKey, Int>>()
    private val targetAddress: InetAddress = InetAddress.getByName("127.0.0.1")
    private val socket = DatagramSocket()
    private val scheduler = Executors.newSingleThreadScheduledExecutor { task ->
        Thread(task, "FirePad64-RetroPad-UDP").apply { isDaemon = true }
    }

    init {
        // Batch changed states each tick. RetroArch drains multiple queued packets
        // per player during its input poll, so simultaneous button changes must arrive
        // together rather than being serialized one control per frame.
        scheduler.scheduleAtFixedRate({ tick() }, 0L, 17L, TimeUnit.MILLISECONDS)
    }

    fun updateActions(user: Int, actions: Set<String>, analogX: Float, analogY: Float) {
        if (user !in 0..3) return
        val output = linkedMapOf<InputKey, Int>()
        val axes = linkedMapOf<InputKey, Float>()

        fun addAxis(key: InputKey, value: Float) {
            axes[key] = (axes[key] ?: 0f) + value
        }

        addAxis(InputKey(DEVICE_ANALOG, 0, 0), analogX)
        addAxis(InputKey(DEVICE_ANALOG, 0, 1), analogY)

        for (action in actions) {
            val buttonId = buttonIds[action]
            if (buttonId != null) {
                output[InputKey(DEVICE_JOYPAD, 0, buttonId)] = 1
                continue
            }
            when (action) {
                "left_x_neg" -> addAxis(InputKey(DEVICE_ANALOG, 0, 0), -1f)
                "left_x_pos" -> addAxis(InputKey(DEVICE_ANALOG, 0, 0), 1f)
                "left_y_neg" -> addAxis(InputKey(DEVICE_ANALOG, 0, 1), -1f)
                "left_y_pos" -> addAxis(InputKey(DEVICE_ANALOG, 0, 1), 1f)
                "right_x_neg" -> addAxis(InputKey(DEVICE_ANALOG, 1, 0), -1f)
                "right_x_pos" -> addAxis(InputKey(DEVICE_ANALOG, 1, 0), 1f)
                "right_y_neg" -> addAxis(InputKey(DEVICE_ANALOG, 1, 1), -1f)
                "right_y_pos" -> addAxis(InputKey(DEVICE_ANALOG, 1, 1), 1f)
            }
        }

        for ((key, value) in axes) {
            val scaled = (value.coerceIn(-1f, 1f) * 32767f).toInt()
            if (scaled != 0) output[key] = scaled
        }
        desiredStates[user] = output
    }

    private fun tick() {
        for (user in 0..3) flushOne(user)
    }

    private fun flushOne(user: Int) {
        val desired = desiredStates[user] ?: emptyMap()
        val sent = lastSent.getOrPut(user) { linkedMapOf() }
        val keys = (sent.keys + desired.keys).toSet()
        val changes = keys.mapNotNull { key ->
            val oldValue = sent[key] ?: 0
            val newValue = desired[key] ?: 0
            if (oldValue == newValue) null else key to newValue
        }.sortedBy { if (it.second == 0) 0 else 1 }
        // Send every pending transition in this batch. The RetroArch receiver drains
        // multiple Remote RetroPad messages per input poll; sending only one transition
        // per tick can drop quick taps and delay simultaneous button combinations.
        for ((key, newValue) in changes) {
            try {
                sendPacket(user, key, newValue)
                if (newValue == 0) sent.remove(key) else sent[key] = newValue
            } catch (error: Exception) {
                Log.w(TAG, "Could not send Remote RetroPad input", error)
                break
            }
        }
    }

    private fun sendPacket(user: Int, key: InputKey, state: Int) {
        val bytes = ByteBuffer.allocate(20).order(ByteOrder.LITTLE_ENDIAN)
            .putInt(user)
            .putInt(key.device)
            .putInt(key.index)
            .putInt(key.id)
            .putShort(state.toShort())
            .putShort(0)
            .array()
        val packet = DatagramPacket(bytes, bytes.size, targetAddress, BASE_PORT + user)
        socket.send(packet)
    }
}
''', encoding="utf-8")


# ---------------- NES directional joystick and reliable pointer releases ----------------
replace_once(
    html_path,
    '''        <div class="left-side">
          <div class="stick-label">DIRECTION PAD</div>
          <div class="snes-dpad">
            <span></span><button class="dpad-key dpad-up" data-control="NES_D_UP">▲</button><span></span>
            <button class="dpad-key dpad-left" data-control="NES_D_LEFT">◀</button><span class="dpad-center"></span><button class="dpad-key dpad-right" data-control="NES_D_RIGHT">▶</button>
            <span></span><button class="dpad-key dpad-down" data-control="NES_D_DOWN">▼</button><span></span>
          </div>
        </div>''',
    '''        <div class="left-side">
          <div class="stick-label">DIRECTION STICK</div>
          <div id="nes-joystick" class="nes-joystick" role="application" aria-label="NES directional joystick">
            <div class="nes-joystick-guides" aria-hidden="true"></div>
            <div id="nes-joystick-knob" class="nes-joystick-knob" aria-hidden="true"></div>
          </div>
        </div>''',
    "Replace NES D-pad with virtual directional joystick"
)

# Replace the SNES cross D-pad with the same draggable stick interaction as NES.
replace_once(
    html_path,
    '''          <div class="stick-label">DIRECTION PAD</div>
          <div class="snes-dpad">
            <span></span><button class="dpad-key dpad-up" data-control="SNES_D_UP">▲</button><span></span>
            <button class="dpad-key dpad-left" data-control="SNES_D_LEFT">◀</button><span class="dpad-center"></span><button class="dpad-key dpad-right" data-control="SNES_D_RIGHT">▶</button>
            <span></span><button class="dpad-key dpad-down" data-control="SNES_D_DOWN">▼</button><span></span>
          </div>''',
    '''          <div class="stick-label">DIRECTION STICK</div>
          <div id="snes-joystick" class="nes-joystick" role="application" aria-label="SNES directional joystick">
            <div class="nes-joystick-guides" aria-hidden="true"></div>
            <div id="snes-joystick-knob" class="nes-joystick-knob" aria-hidden="true"></div>
          </div>''',
    "Replace SNES D-pad with virtual directional joystick"
)

pointer_fix_js = r"""
  // Use pointer capture for reliable multi-touch press/release on mobile browsers.
  // These document capture listeners run before legacy per-button handlers.
  const firepadButtonPointers = new Map();
  const nesJoystickDirections = new Set();
  const snesJoystickDirections = new Set();
  let snesJoystickPointerId = null;
  const snesJoystick = $('snes-joystick');
  const snesJoystickKnob = $('snes-joystick-knob');
  let nesJoystickPointerId = null;
  const nesJoystick = $('nes-joystick');
  const nesJoystickKnob = $('nes-joystick-knob');

  function activeControllerPanel(element) {
    const panel = element && element.closest ? element.closest('[data-profile-panel]') : null;
    return !!panel && !panel.classList.contains('hidden');
  }

  function syncPointerButtons() {
    const active = new Set(firepadButtonPointers.values());
    nesJoystickDirections.forEach(name => active.add(name));
    snesJoystickDirections.forEach(name => active.add(name));
    state.buttons.clear();
    active.forEach(name => state.buttons.add(name));
    drawPressed();
    sendState();
  }

  function resetNesJoystickVisual() {
    if (nesJoystickKnob) nesJoystickKnob.style.transform = 'translate(-50%, -50%)';
  }

  function clearAllPointerInputs() {
    firepadButtonPointers.clear();
    nesJoystickPointerId = null;
    nesJoystickDirections.clear();
    resetNesJoystickVisual();
    snesJoystickPointerId = null;
    snesJoystickDirections.clear();
    resetSnesJoystickVisual();
    syncPointerButtons();
  }

  function updateNesJoystick(event) {
    if (!nesJoystick) return;
    const rect = nesJoystick.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const maxRadius = Math.max(20, Math.min(rect.width, rect.height) * 0.34);
    let dx = event.clientX - cx;
    let dy = event.clientY - cy;
    const length = Math.hypot(dx, dy);
    if (length > maxRadius) {
      dx = dx / length * maxRadius;
      dy = dy / length * maxRadius;
    }
    if (nesJoystickKnob) {
      nesJoystickKnob.style.transform = 'translate(calc(-50% + ' + dx + 'px), calc(-50% + ' + dy + 'px))';
    }

    const x = dx / maxRadius;
    const y = dy / maxRadius;
    const next = new Set();
    const deadzone = 0.25;
    if (y < -deadzone) next.add('NES_D_UP');
    if (y > deadzone) next.add('NES_D_DOWN');
    if (x < -deadzone) next.add('NES_D_LEFT');
    if (x > deadzone) next.add('NES_D_RIGHT');

    const before = Array.from(nesJoystickDirections).sort().join(',');
    const after = Array.from(next).sort().join(',');
    if (before !== after) {
      nesJoystickDirections.clear();
      next.forEach(name => nesJoystickDirections.add(name));
      syncPointerButtons();
    }
  }

  function releasePointerInput(event) {
    if (firepadButtonPointers.has(event.pointerId)) {
      event.preventDefault();
      event.stopImmediatePropagation();
      firepadButtonPointers.delete(event.pointerId);
      syncPointerButtons();
      return true;
    }
    if (nesJoystickPointerId === event.pointerId) {
      event.preventDefault();
      event.stopImmediatePropagation();
      nesJoystickPointerId = null;
      nesJoystickDirections.clear();
      resetNesJoystickVisual();
      syncPointerButtons();
      return true;
    }
    return false;
  }

  document.addEventListener('pointerdown', event => {
    const target = event.target instanceof Element ? event.target : null;
    if (!target) return;

    const stick = target.closest('#nes-joystick');
    if (stick && activeControllerPanel(stick)) {
      event.preventDefault();
      event.stopImmediatePropagation();
      if (nesJoystickPointerId === null) {
        nesJoystickPointerId = event.pointerId;
        try { stick.setPointerCapture(event.pointerId); } catch (_) {}
        updateNesJoystick(event);
      }
      return;
    }

    const button = target.closest('button[data-control]');
    if (!button || !activeControllerPanel(button)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    firepadButtonPointers.set(event.pointerId, button.dataset.control);
    try { button.setPointerCapture(event.pointerId); } catch (_) {}
    syncPointerButtons();
  }, true);

  document.addEventListener('pointermove', event => {
    if (nesJoystickPointerId !== event.pointerId) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    updateNesJoystick(event);
  }, true);

  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(type => {
    document.addEventListener(type, releasePointerInput, true);
  });

  document.addEventListener('click', event => {
    const target = event.target instanceof Element ? event.target : null;
    if (!target) return;
    const button = target.closest('button[data-control]');
    const stick = target.closest('#nes-joystick');
    if ((button && activeControllerPanel(button)) || (stick && activeControllerPanel(stick))) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  }, true);

  // Suppress legacy touch/mouse handlers so they cannot create unmatched presses.
  ['touchstart', 'touchmove', 'touchend', 'touchcancel', 'mousedown', 'mouseup'].forEach(type => {
    document.addEventListener(type, event => {
      const target = event.target instanceof Element ? event.target : null;
      if (!target) return;
      const control = target.closest('button[data-control], #nes-joystick, #snes-joystick');
      if (!control || !activeControllerPanel(control)) return;
      event.preventDefault();
      event.stopImmediatePropagation();
    }, {capture:true, passive:false});
  });

  window.addEventListener('blur', clearAllPointerInputs);
  window.addEventListener('pagehide', clearAllPointerInputs);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) clearAllPointerInputs();
  });


  // SNES uses the same analog-style finger interaction, translated to digital SNES directions.
  function resetSnesJoystickVisual() {
    if (snesJoystickKnob) snesJoystickKnob.style.transform = 'translate(-50%, -50%)';
  }
  function updateSnesJoystick(event) {
    if (!snesJoystick) return;
    const rect = snesJoystick.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const maxRadius = Math.max(20, Math.min(rect.width, rect.height) * 0.34);
    let dx = event.clientX - cx;
    let dy = event.clientY - cy;
    const length = Math.hypot(dx, dy);
    if (length > maxRadius) {
      dx = dx / length * maxRadius;
      dy = dy / length * maxRadius;
    }
    if (snesJoystickKnob) {
      snesJoystickKnob.style.transform = 'translate(calc(-50% + ' + dx + 'px), calc(-50% + ' + dy + 'px))';
    }
    const x = dx / maxRadius;
    const y = dy / maxRadius;
    const next = new Set();
    const deadzone = 0.25;
    if (y < -deadzone) next.add('SNES_D_UP');
    if (y > deadzone) next.add('SNES_D_DOWN');
    if (x < -deadzone) next.add('SNES_D_LEFT');
    if (x > deadzone) next.add('SNES_D_RIGHT');
    const before = Array.from(snesJoystickDirections).sort().join(',');
    const after = Array.from(next).sort().join(',');
    if (before !== after) {
      snesJoystickDirections.clear();
      next.forEach(name => snesJoystickDirections.add(name));
      syncPointerButtons();
    }
  }
  function releaseSnesJoystick(event) {
    if (snesJoystickPointerId !== event.pointerId) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    snesJoystickPointerId = null;
    snesJoystickDirections.clear();
    resetSnesJoystickVisual();
    syncPointerButtons();
  }
  document.addEventListener('pointerdown', event => {
    const target = event.target instanceof Element ? event.target : null;
    const stick = target && target.closest('#snes-joystick');
    if (!stick || !activeControllerPanel(stick) || snesJoystickPointerId !== null) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    snesJoystickPointerId = event.pointerId;
    try { stick.setPointerCapture(event.pointerId); } catch (_) {}
    updateSnesJoystick(event);
  }, true);
  document.addEventListener('pointermove', event => {
    if (snesJoystickPointerId !== event.pointerId) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    updateSnesJoystick(event);
  }, true);
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(type => {
    document.addEventListener(type, releaseSnesJoystick, true);
  });
  document.addEventListener('click', event => {
    const target = event.target instanceof Element ? event.target : null;
    const stick = target && target.closest('#snes-joystick');
    if (stick && activeControllerPanel(stick)) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  }, true);

  // Profile changes, reconnects and Release All must discard any live pointer state.
  document.addEventListener('change', event => {
    if (event.target && event.target.id === 'profile-select') clearAllPointerInputs();
  }, true);
  document.addEventListener('click', event => {
    const target = event.target instanceof Element ? event.target : null;
    if (target && target.closest('#controller-reconnect, .release-button')) clearAllPointerInputs();
  }, true);
"""

replace_once(
    js_path,
    '''  populateCalibration();
  openSocket();''',
    '''  populateCalibration();
  openSocket();
''' + pointer_fix_js,
    "Add pointer-captured button releases and NES virtual joystick"
)

nes_css = """
/* NES profile: large touch-friendly directional joystick */
.nes-joystick{
  position:relative;width:min(46vw,190px);height:min(46vw,190px);
  min-width:152px;min-height:152px;max-width:35vh;max-height:35vh;
  border-radius:50%;border:2px solid #73839a99;
  background:radial-gradient(circle at 50% 45%,#3d4b60 0%,#263449 58%,#172235 100%);
  box-shadow:inset 0 5px 18px #0008,0 7px 15px #0007;
  touch-action:none;user-select:none;-webkit-user-select:none;
}
.nes-joystick-guides{
  position:absolute;inset:9%;border-radius:50%;
  background:
    linear-gradient(90deg,transparent 49.4%,#aab7c522 49.4%,#aab7c522 50.6%,transparent 50.6%),
    linear-gradient(0deg,transparent 49.4%,#aab7c522 49.4%,#aab7c522 50.6%,transparent 50.6%);
  border:1px solid #aab7c533;pointer-events:none;
}
.nes-joystick-knob{
  position:absolute;left:50%;top:50%;width:38%;height:38%;border-radius:50%;
  transform:translate(-50%,-50%);pointer-events:none;
  border:2px solid #aebbd0aa;
  background:radial-gradient(circle at 35% 28%,#aab8ca,#65768e 55%,#39485e 100%);
  box-shadow:inset 0 -6px 10px #18233499,0 5px 12px #0009;
}
@media (orientation:landscape){
  .nes-joystick{width:min(34vh,174px);height:min(34vh,174px);min-width:126px;min-height:126px}
}
"""
if "NES profile: large touch-friendly directional joystick" not in css:
    css_path.write_text(css_path.read_text(encoding="utf-8").rstrip() + "\n" + nes_css, encoding="utf-8")


# ---------------- PIN-free local-network pairing ----------------
import re

def regex_replace_once(path: Path, pattern: str, replacement: str, label: str):
    original = path.read_text(encoding="utf-8")
    updated, count = re.subn(pattern, lambda match: replacement, original, count=1, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit("{}: expected one match in {}, found {}".format(label, path, count))
    path.write_text(updated, encoding="utf-8")

main_activity_path = main / "java/com/firepad64/receiver/MainActivity.kt"
service_path = main / "java/com/firepad64/receiver/ReceiverService.kt"

# The phone now asks to pair without sending a code. The receiver accepts that
# handshake for clients able to reach its private-LAN HTTP/WebSocket endpoint.
regex_replace_once(
    server_path,
    r'(?ms)^[ \t]*"pair"[ \t]*->[ \t]*\{\n.*?^[ \t]*\}[ \t]*(?=\n[ \t]*"state"[ \t]*->)',
    '''                        "pair" -> {
                            authorized = true
                            val result = JSONObject()
                                .put("type", "paired")
                                .put("version", "0.2.0")
                                .put("map", TouchMap.export(appContext))
                            send(result.toString())
                        }''',
    "Remove PIN validation from WebSocket pairing"
)
regex_replace_once(
    server_path,
    r'(?m)^[ \t]*private val pairingCode: String,[ \t]*\n',
    "",
    "Remove pairing code from receiver constructor"
)
server_code = server_path.read_text(encoding="utf-8")
server_code = server_code.replace("import java.security.SecureRandom\n", "")
server_code, count = re.subn(
    r'(?m)^[ \t]*fun newPairingCode\(\): String = \(100000 \+ SecureRandom\(\)\.nextInt\(900000\)\)\.toString\(\)[ \t]*\n',
    "",
    server_code
)
if count != 1:
    raise SystemExit("Expected one generated-PIN function in {}".format(server_path))
server_path.write_text(server_code, encoding="utf-8")

replace_once(
    service_path,
    "            val pairingCode = PIN ?: ControllerServer.newPairingCode().also { PIN = it }\n",
    "",
    "Remove generated pairing code from service startup"
)
replace_once(
    service_path,
    "            server = ControllerServer(applicationContext, pairingCode).also {\n",
    "            server = ControllerServer(applicationContext).also {\n",
    "Start receiver without pairing code"
)
regex_replace_once(
    service_path,
    r'\n[ \t]*companion object \{\n[ \t]*@Volatile var PIN: String\? = null\n[ \t]*\}\n(?=\})',
    "\n",
    "Remove stored pairing PIN"
)

# MainActivity QR now points directly to the local controller address.
regex_replace_once(
    main_activity_path,
    r'(?m)^[ \t]*private lateinit var pinLabel: TextView[ \t]*\n',
    "",
    "Remove pairing-code view field"
)
regex_replace_once(
    main_activity_path,
    r'(?m)^[ \t]*pinLabel = label\("PAIR CODE.*\n',
    "",
    "Remove pairing-code label"
)
regex_replace_once(
    main_activity_path,
    r'(?m)^[ \t]*info\.addView\(pinLabel\)[ \t]*\n',
    "",
    "Remove pairing-code label from receiver screen"
)
regex_replace_once(
    main_activity_path,
    r'(?m)^[ \t]*val pin = ReceiverService\.PIN.*\n',
    "",
    "Stop generating a pairing code for the QR URL"
)
url_line = '        val url = if (ip != null) "http://' + chr(36) + 'ip:' + chr(36) + '{ControllerServer.PORT}/" else null\n'
regex_replace_once(
    main_activity_path,
    r'(?m)^[ \t]*val url = if \(ip != null\).*\n',
    url_line,
    "Remove PIN query parameter from QR URL"
)
regex_replace_once(
    main_activity_path,
    r'(?m)^[ \t]*pinLabel\.text =.*\n',
    "",
    "Remove pairing-code screen text"
)
activity_source = main_activity_path.read_text(encoding="utf-8")
instruction_needle = '        info.addView(label("1. Scan the QR code'
instruction_start = activity_source.find(instruction_needle)
if instruction_start < 0:
    raise SystemExit("Could not find receiver setup instructions for pairing notice")
instruction_end = activity_source.find("\n", instruction_start)
if instruction_end < 0:
    raise SystemExit("Could not locate the end of receiver setup instructions")
activity_source = (
    activity_source[:instruction_end + 1]
    + '        info.addView(label("PIN-free pairing: any device on this Wi-Fi can connect while FirePad 64 is running. Use a trusted network.", 13f, Color.LTGRAY))\n'
    + activity_source[instruction_end + 1:]
)
main_activity_path.write_text(activity_source, encoding="utf-8")

# The browser PWA no longer requires a query parameter or saved PIN.
replace_once(
    js_path,
    """    const pin = new URLSearchParams(location.search).get('pin') || localStorage.getItem('firepad64-pin');
    if (!pin) { setConnection('No pairing code. Scan the QR code on your Fire TV.','offline'); return; }
    localStorage.setItem('firepad64-pin', pin);
""",
    "",
    "Remove browser-side pairing PIN requirement"
)
replace_once(
    js_path,
    "      send({type:'pair',pin});",
    "      send({type:'pair'});",
    "Send PIN-free pairing handshake"
)

# Fail the build if any active PIN dependency remains in the connection flow.
for check_path in (js_path, server_path, service_path, main_activity_path):
    source = check_path.read_text(encoding="utf-8")
    if "firepad64-pin" in source or "pairingCode" in source or "newPairingCode" in source:
        raise SystemExit("PIN dependency remains in {}".format(check_path))

print("Applied RetroArch Network RetroPad mapping and four-player input.")
