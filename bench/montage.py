"""Figure of typical results: one row per task, cropped from the contact sheets. usage: montage.py out.png model task..."""
import sys; from PIL import Image, ImageDraw, ImageFont
out, m, T = sys.argv[1], ["haiku", "sonnet", "opus"].index(sys.argv[2]), sys.argv[3:]; W = 300; S = Image.new("RGB", (7 * W, 40 + len(T) * (W + 24)), "white"); D = ImageDraw.Draw(S); f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
for i, n in enumerate(["reference", "CadQuery", "build123d", "FreeCAD", "SolidCraft", "OpenSCAD", "xyzcadrs"]): D.text((i * W + 10, 8), n, fill="black", font=f)
for k, t in enumerate(T):
    I = Image.open(f"../gallery/{t}_r1.png"); y = 40 + k * (W + 24); S.paste(I.crop((0, 64, W, 64 + W)), (0, y + 24)); S.paste(I.crop((W, 40 + m * (W + 24), 7 * W, 40 + (m + 1) * (W + 24))), (W, y))
S.save(out)
