"""PCB akışı: yerleşim -> DSN -> Freerouting -> SES içe al -> DRC.

python pcb_akis.py          (sistem Python'u; KiCad Python'unu ve Java'yı kendisi çağırır)
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'sensor-dugumu')
KPY = r'C:/Users/kaenn/AppData/Local/Programs/KiCad/10.0/bin/python.exe'
FR = r'C:\yka-tools\freerouting\freerouting-2.6.0.jar'


def run(args, cwd=HERE, show=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = r.stdout + r.stderr
    for line in out.splitlines():
        if show is None or any(s in line for s in show):
            print(line)
    if r.returncode != 0:
        raise SystemExit('başarısız: %s' % args[:3])
    return out


def main():
    run([KPY, 'pcb_uret.py', 'yerlesim'])
    # -l en şart: yoksa günlük bozuk Türkçe karakterle yazılır
    run(['java', '-jar', FR, '-de', 'sensor-dugumu.dsn', '-do', 'sensor-dugumu.ses', '-mp', '30', '-l', 'en'],
        cwd=D, show=['Auto-routing stage completed', 'Step slide'])
    run([KPY, 'pcb_uret.py', 'ses'])
    r = subprocess.run([sys.executable, 'drc_ozet.py'] + sys.argv[1:], cwd=HERE)
    sys.exit(r.returncode)


if __name__ == '__main__':
    main()
