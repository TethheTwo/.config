#!/usr/bin/env python3
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('GtkLayerShell', '0.1')
from gi.repository import Gtk, GtkLayerShell, Gdk, GLib
import subprocess
import os
import signal
import sys

LOCK = '/tmp/wifi-popup.lock'

CSS = b"""
window { background: transparent; }
.popup { background: rgba(17,17,17,0.95); border-radius: 8px; padding: 6px 0; min-width: 280px; }
.title { color: #fff; font-size: 14px; font-weight: bold; padding: 4px 12px; }
.subtitle { color: #66ff66; font-size: 12px; padding: 0 12px 4px; }
.subtitle-off { color: #ff5050; font-size: 12px; padding: 0 12px 4px; }
.sep { background: rgba(255,255,255,0.1); min-height: 1px; margin: 4px 8px; }
.row:hover { background: rgba(255,255,255,0.08); }
.net-name { color: #e0e0e0; font-size: 13px; }
.net-active { color: #66ff66; font-size: 10px; }
.net-signal { color: #66cccc; font-size: 11px; }
.action { color: #e0e0e0; font-size: 13px; }
.action-danger { color: #ff5050; font-size: 13px; }
.pw-label { color: #e0e0e0; font-size: 13px; padding: 8px 12px 4px; }
.pw-entry { background: rgba(255,255,255,0.1); color: #fff; border: 1px solid rgba(255,255,255,0.2); border-radius: 4px; padding: 4px 8px; margin: 4px 12px; font-size: 13px; }
.pw-btn { color: #66ccff; font-size: 13px; padding: 6px 12px; }
.pw-btn:hover { background: rgba(255,255,255,0.08); }
.pw-btn-cancel { color: #999; font-size: 13px; padding: 6px 12px; }
.pw-btn-cancel:hover { background: rgba(255,255,255,0.08); }
.arrow { color: rgba(17,17,17,0.95); font-size: 18px; margin-bottom: -4px; }
"""

class WifiPopup(Gtk.Window):
    def __init__(self):
        super().__init__()
        self.set_decorated(False)
        self.set_resizable(False)
        
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        
        self.wifi_dev = self._wifi_device()
        
        self.outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        
        arrow = Gtk.Label(label="▲")
        arrow.get_style_context().add_class("arrow")
        arrow.set_halign(Gtk.Align.END)
        arrow.set_margin_end(60)
        self.outer.pack_start(arrow, False, False, 0)
        
        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.content.get_style_context().add_class("popup")
        self._populate()
        
        self.outer.pack_start(self.content, False, False, 0)
        self.add(self.outer)
        
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 32)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 200)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
        
        self.show_all()
        self.connect("key-press-event", self._on_key)
    
    def _wifi_device(self):
        try:
            r = subprocess.run(['nmcli', '-t', '-f', 'TYPE,DEVICE', 'device'],
                              capture_output=True, text=True)
            for line in r.stdout.strip().split('\n'):
                if line.startswith('wifi:'):
                    return line.split(':')[1]
        except:
            pass
        return None
    
    def _wifi_on(self):
        try:
            r = subprocess.run(['nmcli', 'radio', 'wifi'], capture_output=True, text=True)
            return r.stdout.strip() == 'enabled'
        except:
            return False
    
    def _current_ssid(self):
        try:
            r = subprocess.run(['nmcli', '-t', '-f', 'ACTIVE,SSID', 'device', 'wifi'],
                              capture_output=True, text=True)
            for line in r.stdout.strip().split('\n'):
                if line.startswith('yes:'):
                    s = line[4:]
                    return s if s else None
        except:
            pass
        return None
    
    def _is_saved(self, ssid):
        try:
            r = subprocess.run(['nmcli', '-t', '-f', 'NAME', 'connection', 'show'],
                              capture_output=True, text=True)
            return ssid in r.stdout.strip().split('\n')
        except:
            return False
    
    def _networks(self):
        try:
            r = subprocess.run(['nmcli', '-t', '-f', 'ACTIVE,SSID,SIGNAL,SECURITY',
                               'device', 'wifi', 'list'], capture_output=True, text=True)
            nets, seen = [], set()
            for line in r.stdout.strip().split('\n'):
                if not line: continue
                parts = line.split(':', 3)
                if len(parts) >= 4:
                    ssid = parts[1]
                    if ssid and ssid not in seen:
                        seen.add(ssid)
                        nets.append({'active': parts[0]=='yes', 'ssid': ssid,
                                    'signal': int(parts[2]) if parts[2] else 0,
                                    'security': parts[3]})
            return sorted(nets, key=lambda x: x['signal'], reverse=True)
        except:
            return []
    
    def _populate(self):
        for child in self.content.get_children():
            self.content.remove(child)
        
        wifi_on = self._wifi_on()
        current = self._current_ssid()
        
        title = Gtk.Label(label="WiFi")
        title.get_style_context().add_class("title")
        title.set_halign(Gtk.Align.START)
        self.content.pack_start(title, False, False, 0)
        
        if wifi_on and current:
            st = Gtk.Label(label=f"Conectado: {current}")
            st.get_style_context().add_class("subtitle")
        elif wifi_on:
            st = Gtk.Label(label="Desconectado")
            st.get_style_context().add_class("subtitle-off")
        else:
            st = Gtk.Label(label="Desactivado")
            st.get_style_context().add_class("subtitle-off")
        st.set_halign(Gtk.Align.START)
        self.content.pack_start(st, False, False, 0)
        
        self._sep()
        
        if wifi_on:
            nets = self._networks()
            if nets:
                scroll = Gtk.ScrolledWindow()
                scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
                scroll.set_max_content_height(220)
                scroll.set_propagate_natural_height(True)
                
                nb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
                for net in nets[:15]:
                    nb.pack_start(self._net_row(net, current), False, False, 0)
                scroll.add(nb)
                self.content.pack_start(scroll, False, False, 0)
                self._sep()
            
            self.content.pack_start(self._action("Actualizar", self._refresh), False, False, 0)
            
            if current:
                self.content.pack_start(self._action("Desconectar", self._disconnect), False, False, 0)
                self.content.pack_start(self._action("Olvidar red", self._forget, True), False, False, 0)
            
            self.content.pack_start(self._action("Desactivar WiFi", self._off), False, False, 0)
        else:
            self.content.pack_start(self._action("Activar WiFi", self._on), False, False, 0)
        
        self.content.show_all()
    
    def _sep(self):
        s = Gtk.Separator()
        s.get_style_context().add_class("sep")
        self.content.pack_start(s, False, False, 2)
    
    def _net_row(self, net, current):
        eb = Gtk.EventBox()
        eb.get_style_context().add_class("row")
        h = Gtk.Box(spacing=8)
        h.set_margin_start(10); h.set_margin_end(10)
        h.set_margin_top(4); h.set_margin_bottom(4)
        
        name = Gtk.Label(label=net['ssid'])
        name.get_style_context().add_class("net-name")
        name.set_halign(Gtk.Align.START)
        name.set_hexpand(True)
        name.set_ellipsize(Pango.EllipsizeMode.END)
        h.pack_start(name, True, True, 0)
        
        if net['active']:
            dot = Gtk.Label(label="●")
            dot.get_style_context().add_class("net-active")
            h.pack_start(dot, False, False, 0)
        
        sig = Gtk.Label(label=f"{net['signal']}%")
        sig.get_style_context().add_class("net-signal")
        h.pack_start(sig, False, False, 0)
        
        eb.add(h)
        if not net['active']:
            eb.connect("button-press-event", lambda w, e, n=net: self._on_net_click(n))
        return eb
    
    def _on_net_click(self, net):
        if net['security'] and net['security'] != '--' and not self._is_saved(net['ssid']):
            self._ask_password(net['ssid'])
        else:
            self._connect(net['ssid'], '')
    
    def _action(self, text, cb, danger=False):
        eb = Gtk.EventBox()
        eb.get_style_context().add_class("row")
        h = Gtk.Box()
        h.set_margin_start(10); h.set_margin_end(10)
        h.set_margin_top(4); h.set_margin_bottom(4)
        
        lbl = Gtk.Label(label=text)
        lbl.get_style_context().add_class("action-danger" if danger else "action")
        lbl.set_halign(Gtk.Align.START)
        h.pack_start(lbl, True, True, 0)
        
        eb.add(h)
        eb.connect("button-press-event", lambda w, e: cb())
        return eb
    
    def _ask_password(self, ssid):
        for child in self.content.get_children():
            self.content.remove(child)
        
        title = Gtk.Label(label=f"Conectar a: {ssid}")
        title.get_style_context().add_class("pw-label")
        title.set_halign(Gtk.Align.START)
        self.content.pack_start(title, False, False, 0)
        
        entry = Gtk.Entry()
        entry.get_style_context().add_class("pw-entry")
        entry.set_visibility(False)
        entry.set_invisible_char(chr(9679))
        entry.set_placeholder_text("Contraseña")
        self.content.pack_start(entry, False, False, 0)
        
        btn_box = Gtk.Box(spacing=0)
        cancel = Gtk.EventBox()
        cancel.get_style_context().add_class("row")
        cl = Gtk.Label(label="Cancelar")
        cl.get_style_context().add_class("pw-btn-cancel")
        cl.set_halign(Gtk.Align.START)
        cancel.add(cl)
        cancel.connect("button-press-event", lambda *_: self._populate())
        btn_box.pack_start(cancel, False, False, 0)
        
        connect = Gtk.EventBox()
        connect.get_style_context().add_class("row")
        col = Gtk.Label(label="Conectar")
        col.get_style_context().add_class("pw-btn")
        col.set_halign(Gtk.Align.START)
        connect.add(col)
        connect.connect("button-press-event", lambda *_: self._connect(ssid, entry.get_text()))
        btn_box.pack_start(connect, False, False, 0)
        
        self.content.pack_start(btn_box, False, False, 0)
        
        entry.connect("activate", lambda *_: self._connect(ssid, entry.get_text()))
        
        self.content.show_all()
        entry.grab_focus()
    
    def _connect(self, ssid, password):
        cmd = ['nmcli', 'device', 'wifi', 'connect', ssid]
        if password:
            cmd += ['password', password]
        subprocess.run(cmd, capture_output=True)
        self._quit()
    
    def _disconnect(self):
        if self.wifi_dev:
            subprocess.run(['nmcli', 'device', 'disconnect', self.wifi_dev])
        self._quit()
    
    def _forget(self):
        ssid = self._current_ssid()
        if ssid:
            subprocess.run(['nmcli', 'connection', 'delete', ssid])
        self._quit()
    
    def _refresh(self):
        subprocess.run(['nmcli', 'device', 'wifi', 'rescan'], capture_output=True)
        self._populate()
    
    def _off(self):
        subprocess.run(['nmcli', 'radio', 'wifi', 'off'])
        self._quit()
    
    def _on(self):
        subprocess.run(['nmcli', 'radio', 'wifi', 'on'])
        self._quit()
    
    def _on_key(self, w, e):
        if e.keyval == Gdk.KEY_Escape:
            self._quit()
    
    def _quit(self):
        try:
            os.remove(LOCK)
        except:
            pass
        Gtk.main_quit()

if __name__ == '__main__':
    from gi.repository import Pango
    if os.path.exists(LOCK):
        try:
            with open(LOCK) as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGTERM)
        except:
            pass
        os.remove(LOCK)
        sys.exit(0)
    
    with open(LOCK, 'w') as f:
        f.write(str(os.getpid()))
    
    win = WifiPopup()
    win.connect("destroy", lambda *_: win._quit())
    Gtk.main()
