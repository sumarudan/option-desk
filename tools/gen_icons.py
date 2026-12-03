"""Generates the Android launcher icon + in-app logo resources from the same geometry as branding/logo.svg."""
import os, subprocess
RES = "app/src/main/res"

def rr(x, y, w, h, r):
    if r <= 0:
        return f"M{x},{y}h{w}v{h}h{-w}z"
    return (f"M{x+r},{y}H{x+w-r}A{r},{r} 0 0 1 {x+w},{y+r}V{y+h-r}A{r},{r} 0 0 1 {x+w-r},{y+h}"
            f"H{x+r}A{r},{r} 0 0 1 {x},{y+h-r}V{y+r}A{r},{r} 0 0 1 {x+r},{y}Z")

SHAPES = [  # (path, fill) ; strokes separately
    (rr(24, 80, 60, 3, 1.5), "#5B7BA6"),
    (rr(33.4, 50, 1.6, 26, 0), "#22C55E"), (rr(29.5, 55, 9.4, 16, 1.5), "#22C55E"),
    (rr(48.7, 42, 1.6, 26, 0), "#EF4444"), (rr(44.8, 46, 9.4, 15, 1.5), "#EF4444"),
    (rr(64, 30, 1.6, 30, 0), "#22C55E"), (rr(60.1, 34, 9.4, 20, 1.5), "#22C55E"),
]
STROKES = ["M26,70 L42,58 L52,63 L76,36", "M67.5,35.2 L77.2,34.8 L76.8,44.5"]

def body(indent="        "):
    out = []
    for d, c in SHAPES:
        out.append(f'{indent}<path android:fillColor="{c}" android:pathData="{d}"/>')
    for d in STROKES:
        out.append(f'{indent}<path android:strokeColor="#FBBF24" android:strokeWidth="3.6" android:strokeLineCap="round" '
                   f'android:strokeLineJoin="round" android:fillColor="#00000000" android:pathData="{d}"/>')
    return "\n".join(out)

HDR = ('<?xml version="1.0" encoding="utf-8"?>\n<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
       '    xmlns:aapt="http://schemas.android.com/aapt"\n    android:width="108dp" android:height="108dp"\n'
       '    android:viewportWidth="108" android:viewportHeight="108">\n')
GRAD = ('    <path android:pathData="{d}">\n        <aapt:attr name="android:fillColor">\n'
        '            <gradient android:type="linear" android:startX="0" android:startY="0" android:endX="108" android:endY="108">\n'
        '                <item android:offset="0" android:color="#FF0B1B33"/>\n'
        '                <item android:offset="1" android:color="#FF123C6E"/>\n'
        '            </gradient>\n        </aapt:attr>\n    </path>\n')
os.makedirs(f"{RES}/drawable", exist_ok=True)
open(f"{RES}/drawable/ic_launcher_foreground.xml", "w").write(
    HDR + '    <group android:scaleX="0.78" android:scaleY="0.78" android:pivotX="54" android:pivotY="54">\n'
    + body() + "\n    </group>\n</vector>\n")
open(f"{RES}/drawable/ic_launcher_background.xml", "w").write(HDR + GRAD.format(d="M0,0h108v108h-108z") + "</vector>\n")
open(f"{RES}/drawable/ic_logo.xml", "w").write(HDR + GRAD.format(d=rr(0, 0, 108, 108, 24)) + body("    ") + "\n</vector>\n")
# monochrome (Android 13 themed icons)
mono = body().replace('#22C55E', '#FFFFFFFF').replace('#EF4444', '#FFFFFFFF').replace('#5B7BA6', '#FFFFFFFF').replace('#FBBF24', '#FFFFFFFF')
open(f"{RES}/drawable/ic_launcher_monochrome.xml", "w").write(
    HDR + '    <group android:scaleX="0.78" android:scaleY="0.78" android:pivotX="54" android:pivotY="54">\n' + mono + "\n    </group>\n</vector>\n")
os.makedirs(f"{RES}/mipmap-anydpi-v26", exist_ok=True)
ad = ('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
      '    <background android:drawable="@drawable/ic_launcher_background"/>\n'
      '    <foreground android:drawable="@drawable/ic_launcher_foreground"/>\n'
      '    <monochrome android:drawable="@drawable/ic_launcher_monochrome"/>\n</adaptive-icon>\n')
for n in ("ic_launcher", "ic_launcher_round"):
    open(f"{RES}/mipmap-anydpi-v26/{n}.xml", "w").write(ad)
# legacy PNGs (API 24-25)
svg = open("branding/logo.svg").read()
round_svg = svg.replace('rx="24"', 'rx="54"')
open("/tmp/logo_round.svg", "w").write(round_svg)
for dens, px in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
    d = f"{RES}/mipmap-{dens}"
    os.makedirs(d, exist_ok=True)
    subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px), "branding/logo.svg", "-o", f"{d}/ic_launcher.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px), "/tmp/logo_round.svg", "-o", f"{d}/ic_launcher_round.png"], check=True)
subprocess.run(["rsvg-convert", "-w", "512", "-h", "512", "branding/logo.svg", "-o", "branding/playstore_icon_512.png"], check=True)
print("icons generated")
