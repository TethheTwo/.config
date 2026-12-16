#!/usr/bin/env python3
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('GtkLayerShell', '0.1')
from gi.repository import Gtk, GtkLayerShell, Gdk, GLib, Pango
import subprocess
import os
import signal
import sys

LOCK = '/tmp/bt-popup.lock'

CSS = b"""
window { background: transparent; }
.popup { background: rgba(17,17,17,0.95); border-radius: 8px; padding: 6px 0; min-width: 280px; }
.title { color: #fff; font-size: 14px; font-weight: bold; padding: 4px 12px; }
.subtitle { color: #66ff66; font-size: 12px; padding: 0 12px 4px; }
.subtitle-off { color: #ff5050; font-size: 12px; padding: 0 12px 4px; }
.sep { background: rgba(255,255,255,0.1); min-height: 1px; margin: 4px 8px; }
.row:hover { background: rgba(255,255,255,0.08); }
.dev-name { color: #e0e0e0; font-size: 13px; }
.dev-status { color: #66ff66; font-size: 11px; }
.dev-mac { color: #666; font-size: 10px; }
.action { color: #e0e0e0; font-size: 13px; }
.action-danger { color: #ff5050; font-size: 13px; }
.scanning { color: #66cccc; font-size: 12px; padding: 8px 12px; font-style: italic; }
.arrow { color: rgba(17,17,17,0.95); font-size: 18px; margin-bottom: -4px; }
"""

class BtPopup(Gtk.Window):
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
        
        self.outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        
        arrow = Gtk.Label(label="▲")
        arrow.get_style_context().add_class("arrow")
        arrow.set_halign(Gtk.Align.END)
        arrow.set_margin_end(30)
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
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 120)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
        
        self.show_all()
        self.connect("key-press-event", self._on_key)
    
    def _bt_on(self):
        try:
            r = subprocess.run(['bluetoothctl', 'show'], capture_output=True, text=True)
            for line in r.stdout.split('\n'):
                if 'Powered:' in line:
                    return 'yes' in line
        except:
            pass
        return False
    
    def _connected_devices(self):
        try:
            r = subprocess.run(['bluetoothctl', 'devices', 'Connected'], capture_output=True, text=True)
            devices = []
            for line in r.stdout.strip().split('\n'):
                if line.startswith('Device '):
                    parts = line.split(' ', 2)
                    if len(parts) >= 3:
                        devices.append({'mac': parts[1], 'name': parts[2]})
            return devices
        except:
            return []
    
    def _paired_devices(self):
        try:
            r = subprocess.run(['bluetoothctl', 'devices', 'Paired'], capture_output=True, text=True)
            devices = []
            for line in r.stdout.strip().split('\n'):
                if line.startswith('Device '):
                    parts = line.split(' ', 2)
                    if len(parts) >= 3:
                        devices.append({'mac': parts[1], 'name': parts[2]})
            return devices
        except:
            return []
    
    def _is_connected(self, mac):
        try:
            r = subprocess.run(['bluetoothctl', 'info', mac], capture_output=True, text=True)
            return 'Connected: yes' in r.stdout
        except:
            return False
    
    def _get_battery(self, mac):
        try:
            r = subprocess.run(['bluetoothctl', 'info', mac], capture_output=True, text=True)
            for line in r.stdout.split('\n'):
                if 'Battery Percentage' in line:
                    import re
                    match = re.search(r'\((\d+)\)', line)
                    if match:
                        return match.group(1) + '%'
        except:
            pass
        return None
    
    def _get_audio_device(self):
        try:
            r = subprocess.run(['pactl', 'get-default-sink'], capture_output=True, text=True)
            sink = r.stdout.strip()
            if 'bluez' in sink:
                r2 = subprocess.run(['pactl', 'list', 'sinks', 'short'], capture_output=True, text=True)
                for line in r2.stdout.split('\n'):
                    if sink in line:
                        parts = line.split('\t')
                        if len(parts) >= 2:
                            return parts[1]
        except:
            pass
        return None
    
    def _populate(self):
        for child in self.content.get_children():
            self.content.remove(child)
        
        bt_on = self._bt_on()
        connected = self._connected_devices()
        
        title = Gtk.Label(label="Bluetooth")
        title.get_style_context().add_class("title")
        title.set_halign(Gtk.Align.START)
        self.content.pack_start(title, False, False, 0)
        
        if bt_on:
            if connected:
                st = Gtk.Label(label=f"Conectado: {connected[0]['name']}")
                st.get_style_context().add_class("subtitle")
            else:
                st = Gtk.Label(label="Desconectado")
                st.get_style_context().add_class("subtitle-off")
        else:
            st = Gtk.Label(label="Desactivado")
            st.get_style_context().add_class("subtitle-off")
        st.set_halign(Gtk.Align.START)
        self.content.pack_start(st, False, False, 0)
        
        self._sep()
        
        if bt_on:
            paired = self._paired_devices()
            if paired:
                scroll = Gtk.ScrolledWindow()
                scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
                scroll.set_max_content_height(200)
                scroll.set_propagate_natural_height(True)
                
                db = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
                for dev in paired:
                    is_conn = self._is_connected(dev['mac'])
                    db.pack_start(self._dev_row(dev, is_conn), False, False, 0)
                scroll.add(db)
                self.content.pack_start(scroll, False, False, 0)
                self._sep()
            
            audio_dev = self._get_audio_device()
            if audio_dev:
                audio_lbl = Gtk.Label(label=f"Audio: {audio_dev}")
                audio_lbl.get_style_context().add_class("dev-mac")
                audio_lbl.set_halign(Gtk.Align.START)
                audio_lbl.set_margin_start(10)
                audio_lbl.set_margin_end(10)
                self.content.pack_start(audio_lbl, False, False, 4)
                self._sep()
            
            self.content.pack_start(self._action("Escanear dispositivos", self._scan), False, False, 0)
            
            if connected:
                mac = connected[0]['mac']
                self.content.pack_start(self._action("Desconectar", lambda m=mac: self._disconnect(m)), False, False, 0)
                self.content.pack_start(self._action("Olvidar dispositivo", lambda m=mac: self._forget(m), True), False, False, 0)
            
            self.content.pack_start(self._action("Desactivar Bluetooth", self._off), False, False, 0)
        else:
            self.content.pack_start(self._action("Activar Bluetooth", self._on), False, False, 0)
        
        self.content.show_all()
    
    def _sep(self):
        s = Gtk.Separator()
        s.get_style_context().add_class("sep")
        self.content.pack_start(s, False, False, 2)
    
    def _dev_row(self, dev, is_connected):
        eb = Gtk.EventBox()
        eb.get_style_context().add_class("row")
        h = Gtk.Box(spacing=8)
        h.set_margin_start(10); h.set_margin_end(10)
        h.set_margin_top(4); h.set_margin_bottom(4)
        
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        name = Gtk.Label(label=dev['name'])
        name.get_style_context().add_class("dev-name")
        name.set_halign(Gtk.Align.START)
        vbox.pack_start(name, False, False, 0)
        
        mac_lbl = Gtk.Label(label=dev['mac'])
        mac_lbl.get_style_context().add_class("dev-mac")
        mac_lbl.set_halign(Gtk.Align.START)
        vbox.pack_start(mac_lbl, False, False, 0)
        
        h.pack_start(vbox, True, True, 0)
        
        if is_connected:
            battery = self._get_battery(dev['mac'])
            if battery:
                bat_lbl = Gtk.Label(label=f"🔋 {battery}")
                bat_lbl.get_style_context().add_class("dev-status")
                h.pack_start(bat_lbl, False, False, 0)
            
            dot = Gtk.Label(label="●")
            dot.get_style_context().add_class("dev-status")
            h.pack_start(dot, False, False, 0)
        
        eb.add(h)
        
        mac = dev['mac']
        if not is_connected:
            eb.connect("button-press-event", lambda w, e, m=mac: self._connect(m))
        else:
            eb.connect("button-press-event", lambda w, e, m=mac: self._disconnect(m))
        
        return eb
    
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
    
    def _scan(self):
        for child in self.content.get_children():
            self.content.remove(child)
        
        title = Gtk.Label(label="Bluetooth")
        title.get_style_context().add_class("title")
        title.set_halign(Gtk.Align.START)
        self.content.pack_start(title, False, False, 0)
        
        scanning = Gtk.Label(label="Escaneando...")
        scanning.get_style_context().add_class("scanning")
        scanning.set_halign(Gtk.Align.START)
        self.content.pack_start(scanning, False, False, 0)
        
        self.content.show_all()
        
        subprocess.run(['bluetoothctl', 'scan', 'on'], capture_output=True)
        GLib.timeout_add(5000, self._scan_done)
    
    def _scan_done(self):
        subprocess.run(['bluetoothctl', 'scan', 'off'], capture_output=True)
        self._populate()
        return False
    
    def _connect(self, mac):
        subprocess.run(['bluetoothctl', 'connect', mac], capture_output=True)
        self._populate()
    
    def _disconnect(self, mac):
        subprocess.run(['bluetoothctl', 'disconnect', mac], capture_output=True)
        self._populate()
    
    def _forget(self, mac):
        subprocess.run(['bluetoothctl', 'remove', mac], capture_output=True)
        self._populate()
    
    def _on(self):
        subprocess.run(['bluetoothctl', 'power', 'on'], capture_output=True)
        self._populate()
    
    def _off(self):
        subprocess.run(['bluetoothctl', 'power', 'off'], capture_output=True)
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
    
    win = BtPopup()
    win.connect("destroy", lambda *_: win._quit())
    Gtk.main()
