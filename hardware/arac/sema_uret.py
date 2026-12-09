"""Endüstriyel sensör düğümü şemasını (KiCad 10) betikle üretir.

Kullanım:  python sema_uret.py   ->  ../sensor-dugumu/sensor-dugumu.kicad_sch (+ .kicad_pro)

Her bileşen pininin ucuna kısa bir tel ve ağ etiketi (ya da güç sembolü) konur;
bağlanmayan pinlere bağlantısız (no-connect) işareti konur. Ağ listesi tek yerde
(PARTS) tanımlıdır; PCB betiği de aynı listeyi kullanır.
"""
import json
import math
import os
import uuid

from sexpr import Sym, dump, find, first
import kilib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sensor-dugumu')
NAME = 'sensor-dugumu'
G = 2.54
NC = None  # bağlantısız pin

POWER = {
    'GND': ('power:GND', 'GND'),
    '+3V3': ('power:+3V3', '+3V3'),
    'VBUS': ('power:VBUS', 'VBUS'),
    'VSYS': ('power:VBUS', 'VSYS'),
}

_ns = uuid.UUID('6f1c2a7e-5d2b-4c7a-9a51-0e7c1f3b2d10')


def uid(*k):
    """Kararlı UUID: aynı girdi her çalıştırmada aynı dosyayı üretir."""
    return str(uuid.uuid5(_ns, '/'.join(str(x) for x in k)))


ROOT = uid('root')

# ---------------------------------------------------------------- footprintler
R0603 = 'Resistor_SMD:R_0603_1608Metric'
R1206 = 'Resistor_SMD:R_1206_3216Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
C1206 = 'Capacitor_SMD:C_1206_3216Metric'
LED0603 = 'LED_SMD:LED_0603_1608Metric'
SMA = 'Diode_SMD:D_SMA'
SMB = 'Diode_SMD:D_SMB'
F1206 = 'Fuse:Fuse_1206_3216Metric'
BTN = 'Button_Switch_SMD:SW_SPST_B3U-1000P'

# ---------------------------------------------------------------- bileşenler
# (ref, lib_id, değer, footprint|None(sembolün), (x, y) ızgara adımı, dönüş, {pin: ağ}, ek alanlar)
PARTS = []


def P(ref, lib, val, fp, at, rot, nets, **extra):
    PARTS.append(dict(ref=ref, lib=lib, val=val, fp=fp, at=(at[0] * G, at[1] * G), rot=rot, nets=nets, extra=extra))


# --- Blok 1: saha girişi, koruma, güç yolu (sol üst)
P('J2', 'Connector:Screw_Terminal_01x08', 'Saha klemensi 8P', 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-8-5.08_1x08_P5.08mm_Horizontal',
  (14, 19), 0, {'1': 'VIN_24V', '2': 'LOOP_PWR', '3': 'AI1', '4': 'LOOP_PWR', '5': 'AI2', '6': 'RS485_A', '7': 'RS485_B', '8': 'GND'})
P('F1', 'Device:Polyfuse', '0.5A PTC', F1206, (24, 12), 90, {'1': 'VIN_24V', '2': 'VIN_F'})
P('D1', 'Device:D_Schottky', 'SS54', SMA, (38, 12), 180, {'1': 'VSYS', '2': 'VIN_F'})
P('D2', 'Device:D_TVS', 'SMBJ33CA', SMB, (30, 25), 270, {'1': 'VIN_F', '2': 'GND'})
P('F2', 'Device:Polyfuse', '50mA PTC', F1206, (44, 24), 90, {'1': 'VIN_F', '2': 'LOOP_PWR'})

# --- Blok 2: USB-C servis girişi (sol orta)
P('J1', 'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C (servis)', 'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
  (14, 56), 0, {'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'SH': 'GND',
                'A4': 'VBUS', 'A9': 'VBUS', 'B4': 'VBUS', 'B9': 'VBUS',
                'A5': 'CC1', 'B5': 'CC2', 'A7': 'USB_DN', 'B7': 'USB_DN', 'A6': 'USB_DP', 'B6': 'USB_DP',
                'A8': NC, 'B8': NC})
P('R1', 'Device:R', '5.1k', R0603, (34, 60), 0, {'1': 'CC1', '2': 'GND'})
P('R2', 'Device:R', '5.1k', R0603, (38, 60), 0, {'1': 'CC2', '2': 'GND'})
P('D3', 'Device:D_Schottky', 'SS34', SMA, (36, 45), 180, {'1': 'VSYS', '2': 'VBUS'})
P('U6', 'Power_Protection:USBLC6-2SC6', 'USBLC6-2SC6', None, (48, 70), 0,
  {'1': 'USB_DP', '6': 'USB_DP', '3': 'USB_DN', '4': 'USB_DN', '5': 'VBUS', '2': 'GND'})

# --- Blok 3: 3,3 V buck (orta üst)
P('C1', 'Device:C', '10uF', C1206, (64, 20), 0, {'1': 'VSYS', '2': 'GND'})
P('C2', 'Device:C', '100nF', C0603, (68, 20), 0, {'1': 'VSYS', '2': 'GND'})
P('R3', 'Device:R', '100k', R0603, (72, 12), 0, {'1': 'VSYS', '2': 'BUCK_EN'})
P('U1', 'Regulator_Switching:LMR51430', 'LMR51430XDDCR', None, (82, 20), 0,
  {'3': 'VSYS', '5': 'BUCK_EN', '1': 'GND', '6': 'BUCK_CB', '2': 'BUCK_SW', '4': 'BUCK_FB'})
P('C3', 'Device:C', '100nF', C0603, (94, 12), 0, {'1': 'BUCK_CB', '2': 'BUCK_SW'})
P('L1', 'Device:L', '6.8uH 2A', 'Inductor_SMD:L_APV_ANR4020', (100, 20), 90, {'1': 'BUCK_SW', '2': '+3V3'})
P('R4', 'Device:R', '100k 1%', R0603, (108, 17), 0, {'1': '+3V3', '2': 'BUCK_FB'})
P('R5', 'Device:R', '22.1k 1%', R0603, (108, 26), 0, {'1': 'BUCK_FB', '2': 'GND'})
P('C4', 'Device:C', '22uF', C0805, (114, 20), 0, {'1': '+3V3', '2': 'GND'})
P('C5', 'Device:C', '22uF', C0805, (118, 20), 0, {'1': '+3V3', '2': 'GND'})
P('R6', 'Device:R', '2.2k', R0603, (122, 14), 0, {'1': '+3V3', '2': 'LED_PWR'})
P('D4', 'Device:LED', 'Yeşil', LED0603, (122, 23), 90, {'1': 'GND', '2': 'LED_PWR'})

# --- Blok 4: ESP32-S3 (orta)
P('U2', 'RF_Module:ESP32-S3-WROOM-1', 'ESP32-S3-WROOM-1-N8R2', None, (92, 58), 0, {
    '2': '+3V3', '1': 'GND', '40': 'GND', '41': 'GND', '3': 'ESP_EN', '27': 'BOOT',
    '13': 'USB_DN', '14': 'USB_DP', '37': 'UART0_TX', '36': 'UART0_RX',
    '12': 'I2C_SDA', '17': 'I2C_SCL', '18': 'ADC_ALRT', '19': 'TMP_ALRT',
    '10': 'RS485_TX', '11': 'RS485_RX', '23': 'RS485_DE', '25': 'LED_STAT',
    '39': NC, '38': NC, '15': NC, '4': NC, '5': NC, '6': NC, '7': NC, '20': NC, '21': NC, '22': NC,
    '8': NC, '9': NC, '28': NC, '29': NC, '30': NC, '31': NC, '32': NC, '33': NC, '34': NC, '35': NC,
    '26': NC, '16': NC, '24': NC})
P('R7', 'Device:R', '10k', R0603, (74, 44), 0, {'1': '+3V3', '2': 'ESP_EN'})
P('C6', 'Device:C', '1uF', C0603, (74, 52), 0, {'1': 'ESP_EN', '2': 'GND'})
P('SW2', 'Switch:SW_Push', 'RESET', BTN, (66, 48), 270, {'1': 'ESP_EN', '2': 'GND'})
P('R8', 'Device:R', '10k', R0603, (74, 62), 0, {'1': '+3V3', '2': 'BOOT'})
P('SW1', 'Switch:SW_Push', 'BOOT', BTN, (66, 70), 270, {'1': 'BOOT', '2': 'GND'})
P('C7', 'Device:C', '10uF', C0805, (104, 42), 0, {'1': '+3V3', '2': 'GND'})
P('C8', 'Device:C', '100nF', C0603, (108, 42), 0, {'1': '+3V3', '2': 'GND'})
P('J3', 'Connector_Generic:Conn_01x04', 'UART0', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
  (118, 56), 0, {'1': '+3V3', '2': 'UART0_TX', '3': 'UART0_RX', '4': 'GND'})
P('R9', 'Device:R', '1k', R0603, (116, 66), 0, {'1': 'LED_STAT', '2': 'LED_STAT_A'})
P('D5', 'Device:LED', 'Mavi', LED0603, (116, 75), 90, {'1': 'GND', '2': 'LED_STAT_A'})

# --- Blok 5: RS-485 (sağ orta)
P('U5', 'Interface_UART:THVD1450D', 'THVD1450DR', None, (138, 56), 0, {
    '1': 'RS485_RX', '2': 'RS485_DE', '3': 'RS485_DE', '4': 'RS485_TX', '8': '+3V3', '5': 'GND',
    '6': 'RS485_A', '7': 'RS485_B'})
P('C15', 'Device:C', '100nF', C0603, (148, 46), 0, {'1': '+3V3', '2': 'GND'})
P('R21', 'Device:R', '10k', R0603, (130, 70), 0, {'1': 'RS485_DE', '2': 'GND'})
P('JP1', 'Jumper:SolderJumper_2_Open', 'Sonlandırma', 'Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
  (146, 64), 0, {'1': 'RS485_A', '2': 'RS485_TERM'}, bom=False)
P('R22', 'Device:R', '120R 1/4W', R1206, (153, 68), 0, {'1': 'RS485_TERM', '2': 'RS485_B'})
P('D8', 'Diode:SM712_SOT23', 'SM712', None, (142, 75), 0, {'1': 'RS485_A', '2': 'RS485_B', '3': 'GND'})

# --- Blok 6: 4-20 mA kanalları ve besleme izleme (sol alt)
for i in range(2):
    n = str(i + 1)
    y = 92 + i * 12
    P('R%d' % (10 + i * 3), 'Device:R', '150R 0.1%', R1206, (10, y), 0, {'1': 'AI' + n, '2': 'GND'})
    P('R%d' % (11 + i * 3), 'Device:R', '1k', R0603, (18, y - 3), 90, {'1': 'AI' + n, '2': 'AI%s_F' % n})
    P('C%d' % (10 + i), 'Device:C', '100nF', C0603, (28, y), 0, {'1': 'AI%s_F' % n, '2': 'GND'})
    P('D%d' % (6 + i), 'Diode:BAT54S', 'BAT54S', None, (38, y - 1), 0, {'1': 'GND', '2': '+3V3', '3': 'AI%s_F' % n})
P('R12', 'Device:R', '100k 1%', R0603, (50, 92), 0, {'1': 'VSYS', '2': 'VSYS_MON'})
P('R15', 'Device:R', '10k 1%', R0603, (50, 100), 0, {'1': 'VSYS_MON', '2': 'GND'})
P('C12', 'Device:C', '100nF', C0603, (55, 104), 0, {'1': 'VSYS_MON', '2': 'GND'})

# --- Blok 7: ADC, sıcaklık, I²C (orta alt)
P('U3', 'Analog_ADC:ADS1115IDGS', 'ADS1115IDGS', None, (72, 98), 0, {
    '4': 'AI1_F', '5': 'AI2_F', '6': 'VSYS_MON', '7': NC, '8': '+3V3', '3': 'GND',
    '2': 'ADC_ALRT', '10': 'I2C_SCL', '9': 'I2C_SDA', '1': 'GND'})
P('C13', 'Device:C', '100nF', C0603, (80, 88), 0, {'1': '+3V3', '2': 'GND'})
P('R17', 'Device:R', '4.7k', R0603, (84, 98), 0, {'1': '+3V3', '2': 'I2C_SDA'})
P('R18', 'Device:R', '4.7k', R0603, (88, 98), 0, {'1': '+3V3', '2': 'I2C_SCL'})
P('R19', 'Device:R', '10k', R0603, (92, 98), 0, {'1': '+3V3', '2': 'ADC_ALRT'})
P('U4', 'Sensor_Temperature:TMP102xxDRL', 'TMP102AIDRLR', None, (106, 98), 0, {
    '6': 'I2C_SDA', '1': 'I2C_SCL', '4': '+3V3', '5': '+3V3', '2': 'GND', '3': 'TMP_ALRT'})
P('C14', 'Device:C', '100nF', C0603, (112, 88), 0, {'1': '+3V3', '2': 'GND'})
P('R20', 'Device:R', '10k', R0603, (112, 106), 0, {'1': '+3V3', '2': 'TMP_ALRT'})

# --- Montaj delikleri (şasi topraklı)
for i in range(4):
    P('H%d' % (i + 1), 'Mechanical:MountingHole_Pad', 'M3', 'MountingHole:MountingHole_3.2mm_M3_Pad_Via',
      (138 + i * 5, 90), 0, {'1': 'GND'}, bom=False)

# --- Doğrudan tellerle bağlanan pin çiftleri: (ref, pin, ref, pin, etiket yönü | None)
LINKS = [
    ('R4', '2', 'R5', '1', 'right'),
    ('R6', '2', 'D4', '2', None),
    ('R9', '2', 'D5', '2', None),
    ('R7', '2', 'C6', '1', 'right'),
    ('R12', '2', 'R15', '1', 'right'),
    ('JP1', '2', 'R22', '1', None),
    ('U5', '2', 'U5', '3', 'left'),
]

# --- PWR_FLAG'ler (ERC: güç ağlarını kimin sürdüğü)
FLAGS = [('+3V3', (121, 87)), ('VSYS', (121, 90)), ('VBUS', (121, 93)), ('GND', (130, 87))]

# ---------------------------------------------------------------- çizim yardımcıları
TITLE = 'Endüstriyel sensör düğümü — ESP32-S3, 2×4-20 mA, RS-485 Modbus'

BLOCKS = [
    ('1 · Saha girişi ve koruma', (4, 4), (58, 34)),
    ('2 · USB-C servis girişi', (4, 36), (58, 80)),
    ('3 · 3,3 V regülatör (LMR51430)', (60, 4), (124, 34)),
    ('4 · Denetleyici (ESP32-S3-WROOM-1)', (60, 36), (124, 80)),
    ('5 · RS-485 Modbus RTU', (126, 36), (160, 80)),
    ('6 · 2 × 4–20 mA ve besleme izleme', (4, 82), (58, 112)),
    ('7 · ADC, sıcaklık ve I²C', (60, 82), (116, 112)),
    ('8 · Güç bayrakları ve montaj', (118, 82), (160, 98)),
]

NOTES = [
    'Notlar',
    '1. Besleme: 24 V saha (12–32 V) ya da USB-C 5 V, Schottky OR → VSYS.',
    '2. Buck: Vout = 0,6 V × (1 + 100k / 22,1k) = 3,315 V.',
    '3. 4–20 mA: 150 Ω şönt, 20 mA → 3,00 V; ADS1115 PGA ±4,096 V.',
    '4. VSYS izleme: 100k / 10k bölücü, 33 V → 3,00 V (AIN2).',
    '5. I²C: ADS1115 @0x48 (ADDR=GND), TMP102 @0x49 (ADD0=V+).',
    '6. RS-485: THVD1450; 120 Ω sonlandırma JP1 ile; SM712 korur.',
    '7. Modbus giriş: 30001 CH1 mA, 30003 CH2 mA, 30005 °C (float32),',
    '   30007 besleme V×100, 30008 durum biti.',
    '8. Modbus tutma: 40001 adres, 40002 baud, 40003–40006 ölçek,',
    '   40010 örnekleme (ms).',
    '9. Kondansatörler X7R; C1, C2, C10–C12 50 V, diğerleri 10 V.',
]
NOTES_AT = (127, 7)


def rot(x, y, deg):
    a = math.radians(deg)
    c, s = round(math.cos(a)), round(math.sin(a))
    return x * c - y * s, x * s + y * c


def snap(v):
    return round(v / 1.27) * 1.27


def eff(size=1.27, justify=None, hide=False, bold=False):
    e = [Sym('effects'), [Sym('font'), [Sym('size'), size, size]] + ([[Sym('bold'), Sym('yes')]] if bold else [])]
    if justify:
        e.append([Sym('justify')] + [Sym(j) for j in justify.split()])
    if hide:
        e.append([Sym('hide'), Sym('yes')])
    return e


def label_angle_just(dx, dy):
    """Çıkış yönüne göre etiket açısı ve hizası (ekran koordinatı, y aşağı)."""
    if dx > 0:
        return 0, 'left bottom'
    if dx < 0:
        return 180, 'right bottom'
    if dy < 0:
        return 90, 'left bottom'
    return 270, 'right bottom'


class Sheet:
    def __init__(self):
        self.libs = {}
        self.items = []
        self.pwr_n = 0
        self.netpins = {}
        self.pinpos = {}
        self.linked = {(l[0], l[1]) for l in LINKS} | {(l[2], l[3]) for l in LINKS}

    def lib(self, lib_id):
        if lib_id not in self.libs:
            self.libs[lib_id] = kilib.symbol(lib_id)
        return self.libs[lib_id]

    def wire(self, a, b):
        self.items.append([Sym('wire'), [Sym('pts'), [Sym('xy'), a[0], a[1]], [Sym('xy'), b[0], b[1]]],
                           [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]], [Sym('uuid'), uid('w', a, b)]])

    def label(self, name, at, ang, just):
        self.items.append([Sym('label'), name, [Sym('at'), at[0], at[1], ang], eff(justify=just), [Sym('uuid'), uid('l', name, at)]])

    def nc(self, at):
        self.items.append([Sym('no_connect'), [Sym('at'), at[0], at[1]], [Sym('uuid'), uid('nc', at)]])

    def text(self, s, at, size=1.27, bold=False):
        self.items.append([Sym('text'), s, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), at[0], at[1], 0],
                           eff(size, 'left bottom', bold=bold), [Sym('uuid'), uid('t', s, at)]])

    def rect(self, a, b):
        self.items.append([Sym('rectangle'), [Sym('start'), a[0], a[1]], [Sym('end'), b[0], b[1]],
                           [Sym('stroke'), [Sym('width'), 0.254], [Sym('type'), Sym('dash')], [Sym('color'), 90, 90, 90, 1]],
                           [Sym('fill'), [Sym('type'), Sym('none')]], [Sym('uuid'), uid('r', a, b)]])

    def symbol(self, lib_id, ref, val, fp, at, r, fields=None, in_bom=True, hide_ref=False, on_board=None):
        ls = self.lib(lib_id)
        X, Y = at
        props = []
        for p in find(ls, 'property'):
            key, v = p[1], p[2]
            pat = first(p, 'at')
            hidden = bool(first(p, 'hide')) or any(isinstance(e, list) and first(e, 'hide') for e in find(p, 'effects'))
            if key == 'Reference':
                v = ref
            elif key == 'Value':
                v = val
            elif key == 'Footprint' and fp:
                v = fp
            ox, oy = rot(float(pat[1]), float(pat[2]), r)
            pos = [X + ox, Y - oy]
            ang = 0
            just = None
            if key in ('Reference', 'Value') and lib_id.startswith(('Device:', 'Switch:', 'Jumper:')):
                # KiCad alan açısını sembol dönüşüne göre uygular: yazıyı yatay tutmak için dengele
                ang = 90 if r in (90, 270) else 0
                pp = [rot(t[3], t[4], r) for t in kilib.pins(ls)]
                vertical = abs(pp[0][0] - pp[1][0]) < 0.01
                if vertical:
                    pos = [X + 2.54, Y + (-1.27 if key == 'Reference' else 1.27)]
                    # KiCad hizayı sembol dönüşüyle birlikte çevirir (90° ve 180°'de ters döner)
                    just = 'right' if r in (90, 180) else 'left'
                else:
                    pos = [X, Y + (-3.81 if key == 'Reference' else 3.81)]
            elif key in ('Reference', 'Value') and ref.startswith('U') and r == 0:
                top = max(max(float(first(g, 'start')[2]), float(first(g, 'end')[2]))
                          for u in find(ls, 'symbol') for g in find(u, 'rectangle'))
                pos = [X + 2.54, Y - top - (3.81 if key == 'Reference' else 1.27)]
                just = 'left'
            elif key == 'Value' and lib_id.startswith(('Connector:Screw', 'Connector_Generic:')):
                pos = [X + 3.81, Y]
                just = 'left'
            elif key == 'Value' and lib_id.startswith('Mechanical:'):
                pos = [X + 2.54, Y + 1.27]
                just = 'left'
            elif key == 'Reference' and lib_id.startswith('Mechanical:'):
                pos = [X + 2.54, Y - 1.27]
                just = 'left'
            else:
                ang = 90 if r in (90, 270) else 0
                je = None
                for e in find(p, 'effects'):
                    je = first(e, 'justify')
                if je:
                    just = ' '.join(str(j) for j in je[1:])
                    if r in (90, 180) and just in ('left', 'right'):
                        just = 'right' if just == 'left' else 'left'
            hide = hidden or (key == 'Reference' and hide_ref)
            if key not in ('Reference', 'Value'):
                hide = True
            props.append([Sym('property'), key, v, [Sym('at'), snap(pos[0]) if key in ('Reference', 'Value') else pos[0],
                                                     snap(pos[1]) if key in ('Reference', 'Value') else pos[1], ang],
                          eff(justify=just, hide=hide)])
        for k, v in (fields or {}).items():
            props.append([Sym('property'), k, v, [Sym('at'), X, Y, 0], eff(hide=True)])
        u = uid('s', ref)
        node = [Sym('symbol'), [Sym('lib_id'), lib_id], [Sym('at'), X, Y, r], [Sym('unit'), 1],
                [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes' if in_bom else 'no')],
                [Sym('on_board'), Sym('yes' if (in_bom if on_board is None else on_board) else 'no')], [Sym('dnp'), Sym('no')], [Sym('uuid'), u]] + props
        for pn in sorted({p[0] for p in kilib.pins(ls)}):
            node.append([Sym('pin'), pn, [Sym('uuid'), uid('p', ref, pn)]])
        node.append([Sym('instances'), [Sym('project'), NAME, [Sym('path'), '/' + ROOT, [Sym('reference'), ref], [Sym('unit'), 1]]]])
        self.items.append(node)
        return ls

    def power(self, net, at, out_dir):
        lib_id, val = POWER[net]
        self.pwr_n += 1
        # varsayılan gövde yönü: GND aşağı (270°), diğerleri yukarı (90°)
        base = 270 if net == 'GND' else 90
        ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[out_dir]
        r = (ang - base) % 360 if out_dir[0] == 0 else 0  # yatay uçta dik dursun
        self.symbol(lib_id, '#PWR%02d' % self.pwr_n, val, '', at, r, in_bom=False, hide_ref=True)

    def place(self, part):
        ls = self.symbol(part['lib'], part['ref'], part['val'], part['fp'], part['at'], part['rot'], part['extra'].get('fields'),
                         in_bom=part['extra'].get('bom', True), on_board=True)
        X, Y = part['at']
        seen = {}
        for num, name, typ, px, py, pa, unit in kilib.pins(ls):
            if num not in part['nets']:
                raise SystemExit('%s pin %s (%s) ağ atanmamış' % (part['ref'], num, name))
            net = part['nets'][num]
            ox, oy = rot(px, py, part['rot'])
            pt = (round(X + ox, 4), round(Y - oy, 4))
            if pt in seen:
                if seen[pt] != net:
                    raise SystemExit('%s: aynı konumdaki pinler farklı ağda (%s/%s)' % (part['ref'], seen[pt], net))
                continue
            seen[pt] = net
            if net is not None:
                self.netpins.setdefault(net, []).append('%s.%s' % (part['ref'], num))
            if net is None:
                self.nc(pt)
                continue
            # pin yönü (gövdeye doğru) -> dışa doğru birim vektör (ekran)
            a = math.radians(pa + part['rot'] + 180)
            dx, dy = round(math.cos(a)), -round(math.sin(a))
            self.pinpos[(part['ref'], num)] = (pt, (dx, dy), net)
            if (part['ref'], num) in self.linked:
                continue
            end = (round(pt[0] + dx * G, 4), round(pt[1] + dy * G, 4))
            self.wire(pt, end)
            if net in POWER:
                self.power(net, end, (dx, dy))
            else:
                ang, just = label_angle_just(dx, dy)
                self.label(net, end, ang, just)
        unused = set(part['nets']) - {p[0] for p in kilib.pins(ls)}
        if unused:
            raise SystemExit('%s: sembolde olmayan pin(ler) %s' % (part['ref'], unused))

    def junction(self, at):
        self.items.append([Sym('junction'), [Sym('at'), at[0], at[1]], [Sym('diameter'), 0], [Sym('color'), 0, 0, 0, 0],
                           [Sym('uuid'), uid('j', at)]])

    def link(self, ra, pa, rb, pb, lab):
        (a, _, na), (b, _, nb) = self.pinpos[(ra, pa)], self.pinpos[(rb, pb)]
        if na != nb:
            raise SystemExit('bağlantı %s.%s-%s.%s farklı ağ' % (ra, pa, rb, pb))
        if a[0] != b[0] and a[1] != b[1]:
            c = (b[0], a[1])
            self.wire(a, c)
            self.wire(c, b)
            # ağ adı tel üzerinde (PCB'de anlamlı ad için)
            self.label(na, (snap((a[0] + c[0]) / 2), a[1]), 0, 'left bottom')
            return
        if lab is None:
            self.wire(a, b)
            m = (snap((a[0] + b[0]) / 2), snap((a[1] + b[1]) / 2))
            self.label(na, (m[0], m[1]), 0, 'left bottom')
            return
        m = (snap((a[0] + b[0]) / 2), snap((a[1] + b[1]) / 2))
        self.wire(a, m)
        self.wire(m, b)
        self.junction(m)
        d = {'right': (1, 0), 'left': (-1, 0), 'up': (0, -1), 'down': (0, 1)}[lab]
        e = (round(m[0] + d[0] * G, 4), round(m[1] + d[1] * G, 4))
        self.wire(m, e)
        ang, just = label_angle_just(*d)
        self.label(na, e, ang, just)

    def flag(self, net, at):
        at = (at[0] * G, at[1] * G)
        self.pwr_n += 1
        self.symbol('power:PWR_FLAG', '#FLG%02d' % self.pwr_n, 'PWR_FLAG', '', at, 0, in_bom=False, hide_ref=True)
        end = (at[0] + 4 * G, at[1])
        self.wire(at, end)
        self.power(net, end, (1, 0))

    def write(self, path):
        lib_nodes = [Sym('lib_symbols')] + [self.libs[k] for k in sorted(self.libs)]
        tb = [Sym('title_block'), [Sym('title'), TITLE], [Sym('date'), '2026-12-09'], [Sym('rev'), 'A'],
              [Sym('company'), 'Precision Systems Archive'],
              [Sym('comment'), 1, 'ESP32-S3 · LMR51430 · ADS1115 · TMP102 · THVD1450'],
              [Sym('comment'), 2, 'Üreten betik: hardware/arac/sema_uret.py']]
        doc = [Sym('kicad_sch'), [Sym('version'), 20250610], [Sym('generator'), 'eeschema'], [Sym('generator_version'), '10.0'],
               [Sym('uuid'), ROOT], [Sym('paper'), 'A3'], tb, lib_nodes] + self.items + \
              [[Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]], [Sym('embedded_fonts'), Sym('no')]]
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(dump(doc) + '\n')


def build():
    os.makedirs(OUT, exist_ok=True)
    sh = Sheet()
    for title, a, b in BLOCKS:
        A = (a[0] * G, a[1] * G)
        B = (b[0] * G, b[1] * G)
        sh.rect(A, B)
        sh.text(title, (A[0] + 1.27, A[1] + 3.81), 1.8, bold=True)
    for p in PARTS:
        sh.place(p)
    for l in LINKS:
        sh.link(*l)
    for net, at in FLAGS:
        sh.flag(net, at)
    sh.rect((126 * G, 4 * G), (160 * G, 34 * G))
    for i, line in enumerate(NOTES):
        sh.text(line, (NOTES_AT[0] * G, (NOTES_AT[1] + i * 1.0) * G + (1.27 if i else 0)), 1.27 if i else 1.8, bold=(i == 0))
    sch = os.path.join(OUT, NAME + '.kicad_sch')
    sh.write(sch)
    pro = os.path.join(OUT, NAME + '.kicad_pro')
    data = json.load(open(pro, encoding='utf-8')) if os.path.exists(pro) else {}
    data.setdefault('meta', {'filename': NAME + '.kicad_pro', 'version': 3})
    data['sheets'] = [[ROOT, 'Root']]
    data.setdefault('schematic', {})['page_layout_descr_file'] = NAME + '.kicad_wks'
    with open(pro, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    # proje kütüphane tabloları (kullanılan kütüphaneler, KiCad kurulumundan)
    share = kilib.KICAD
    syms = sorted({p['lib'].split(':')[0] for p in PARTS} | {'power'})
    fps = sorted({(p['fp'] or kilib.prop(sh.lib(p['lib']), 'Footprint')).split(':')[0] for p in PARTS})
    with open(os.path.join(OUT, 'sym-lib-table'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('(sym_lib_table\n  (version 7)\n')
        for s in syms:
            f.write('  (lib (name "%s")(type "KiCad")(uri "%s/symbols/%s.kicad_sym")(options "")(descr ""))\n' % (s, share, s))
        f.write(')\n')
    with open(os.path.join(OUT, 'fp-lib-table'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('(fp_lib_table\n  (version 7)\n')
        for s in fps:
            f.write('  (lib (name "%s")(type "KiCad")(uri "%s/footprints/%s.pretty")(options "")(descr ""))\n' % (s, share, s))
        f.write(')\n')
    # ağ özeti (PCB betiği ve doğrulama için)
    with open(os.path.join(OUT, 'aglar.json'), 'w', encoding='utf-8') as f:
        json.dump({'parts': [{k: p[k] for k in ('ref', 'lib', 'val', 'fp')} | {'nets': p['nets']} for p in PARTS],
                   'nets': {k: sorted(v) for k, v in sorted(sh.netpins.items())}}, f, ensure_ascii=False, indent=1)
    single = [n for n, v in sh.netpins.items() if len(v) < 2 and n not in POWER]
    print('bileşen:', len(PARTS), '| ağ:', len(sh.netpins), '| tek pinli ağ:', single or 'yok')
    return sch


if __name__ == '__main__':
    build()
