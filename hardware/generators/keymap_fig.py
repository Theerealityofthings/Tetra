#!/usr/bin/env python3
"""Draw the QMK keymap layers on the real key positions (parsed from the generated keymap.c / keyboard.json)."""
import os, re, json, pickle, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
import gen
from layout import rrect_poly, CAP
from figures import FINGER
from layout import MODULE_AT

PRETTY = {'KC_SPC': 'Space', 'KC_ENT': 'Enter', 'KC_BSPC': 'Bksp', 'NAV': 'NAV', 'SYM': 'SYM', 'OS_SFT': '1-shot\nShift',
          'KC_DOT': '.', 'KC_COMM': ',', 'KC_QUOT': "'", 'KC_ESC': 'Esc', 'KC_TAB': 'Tab', 'CW_TOGG': 'Caps\nWord',
          'KC_DEL': 'Del', 'KC_INS': 'Ins', 'KC_PGUP': 'PgUp', 'KC_PGDN': 'PgDn', 'KC_HOME': 'Home', 'KC_END': 'End',
          'KC_UP': '↑', 'KC_DOWN': '↓', 'KC_LEFT': '←', 'KC_RGHT': '→', 'KC_MUTE': 'Mute', 'KC_MPRV': 'Prev',
          'KC_VOLD': 'Vol-', 'KC_VOLU': 'Vol+', 'KC_MPLY': 'Play', 'OS_GUI': 'GUI', 'OS_ALT': 'Alt', 'OS_CTL': 'Ctrl',
          'C(KC_Z)': 'Undo', 'C(KC_X)': 'Cut', 'C(KC_C)': 'Copy', 'C(KC_V)': 'Paste', 'C(KC_Y)': 'Redo',
          'KC_EXLM': '!', 'KC_AT': '@', 'KC_HASH': '#', 'KC_DLR': '$', 'KC_PERC': '%', 'KC_AMPR': '&', 'KC_ASTR': '*',
          'KC_SLSH': '/', 'KC_QUES': '?', 'KC_EQL': '=', 'KC_LT': '<', 'KC_LCBR': '{', 'KC_LPRN': '(', 'KC_LBRC': '[',
          'KC_RBRC': ']', 'KC_RPRN': ')', 'KC_RCBR': '}', 'KC_GT': '>', 'KC_TILD': '~', 'KC_GRV': '`', 'KC_BSLS': '\\',
          'KC_PIPE': '|', 'KC_CIRC': '^', 'KC_UNDS': '_', 'KC_MINS': '-', 'KC_PLUS': '+', 'KC_COLN': ':', 'KC_SCLN': ';',
          'KC_LSFT': 'Shift', 'KC_LCTL': 'Ctrl', 'KC_LALT': 'Alt', 'TG(_GAME)': 'GAME\non/off', 'QK_BOOT': 'Boot',
          'STK_TOG': 'Stick\nmode', 'GM_TOG': 'GAME\non/off', 'KC_NO': '', '_______': ''}

def pretty(t):
    if t in PRETTY: return PRETTY[t]
    if re.fullmatch(r'KC_[A-Z0-9]', t): return t[3:]
    if re.fullmatch(r'KC_F\d+', t): return t[3:]
    return t.replace('KC_', '')

def parse(path):
    src = open(path).read()
    layers = {}
    for m in re.finditer(r'\[(_\w+)\] = LAYOUT\((.*?)\n    \)', src, re.S):
        body = re.sub(r'//.*', '', m.group(2))
        toks, depth, cur = [], 0, ''
        for ch in body:
            if ch == '(' : depth += 1
            if ch == ')' : depth -= 1
            if ch == ',' and depth == 0: toks.append(cur.strip()); cur = ''
            else: cur += ch
        if cur.strip(): toks.append(cur.strip())
        layers[m.group(1)] = toks
    return layers

def draw(variant, left_name):
    base = os.path.join(gen.ROOT, 'firmware', 'qmk', 'keyboards', 'choc17', variant)
    order = [k['label'] for k in json.load(open(os.path.join(base, 'keyboard.json')))['layouts']['LAYOUT']['layout']]
    layers = parse(os.path.join(base, 'keymaps', 'default', 'keymap.c'))
    hl = pickle.load(open(os.path.join(gen.HERE, f'{left_name}.pkl'), 'rb'))['half']
    hr = pickle.load(open(os.path.join(gen.HERE, 'typing_right.pkl'), 'rb'))['half']
    DX = 150.0
    keys = {}
    for n, x, y, a in hl['keys']: keys['L' + n] = (x, y, a)
    if hl['joy']: keys['LT1'] = (hl['stick'][0][0], hl['stick'][0][1], None)
    else: keys['LSC'] = None          # plug-in stick module click: not drawn (joystick version: later)
    for n, x, y, a in hr['keys']: keys['R' + n] = (x + DX, y, a)
    names = [n for n in ['_BASE', '_NAV', '_SYM', '_NUM', '_GAMEK' if '_GAMEK' in layers else '_GAME'] if n in layers]
    fig, axs = plt.subplots(len(names), 1, figsize=(12, 5.2 * len(names)))
    for ax, ln in zip(axs, names):
        toks = layers[ln]
        for lab, t in zip(order, toks):
            if keys.get(lab) is None: continue
            x, y, a = keys[lab]
            txt = pretty(t)
            fs = 13 if len(txt) <= 2 else (8 if '\n' in txt or len(txt) > 5 else 9.5)
            if a is None:            # the stick
                ax.add_patch(Circle((x, y), 9, fc='#d9c2d4', ec='black', lw=0.6))
                ax.add_patch(Circle((x, y), 5, fc='#b07aa1', ec='black', lw=0.4))
                ax.text(x, y + 12.5, ('click: ' + txt) if txt else 'click', ha='center', va='center', fontsize=8)
                if ln == '_GAME': ax.text(x, y, 'move', ha='center', va='center', fontsize=8, color='white', weight='bold')
                if lab == 'LSC': ax.text(x, y - 12.5, 'stick module', ha='center', va='center', fontsize=7, color='#666')
                continue
            col = FINGER[lab[1]][0]
            ax.add_patch(Polygon(rrect_poly(x, y, CAP, CAP, a), closed=True, fc=col if txt else '#eeeeee',
                                 ec='black', lw=0.5, alpha=0.9 if txt else 0.6))
            ax.text(x, y, txt, ha='center', va='center', fontsize=fs, color='white' if txt else '#999', weight='bold')
        ax.set_aspect('equal'); ax.autoscale(); ax.invert_yaxis(); ax.axis('off')
        title = {'_BASE': 'BASE  (Graphite; Z = W + V together)', '_NAV': 'NAV  (hold NAV)', '_SYM': 'SYM  (hold SYM)',
                 '_NUM': 'NUM  (hold NAV + SYM)', '_GAME': 'GAME with a stick (joystick version, later)',
                 '_GAMEK': 'GAME  (GAME on/off from NUM; right outer thumb leaves): finger WASD'}[ln]
        ax.set_title(title, fontsize=13, loc='left')
    fig.suptitle(f'choc17 {variant} keymap ({"gaming_left" if variant == "gaming" else "typing_left"} + typing_right)', fontsize=15)
    fig.tight_layout()
    out = os.path.join(gen.ROOT, f'keymap_{variant}.png'); fig.savefig(out, dpi=80); plt.close(fig); print(out)

if __name__ == '__main__':
    draw('typing', 'typing_left'); draw('gaming', 'gaming_left')
