#!/usr/bin/env python3
"""A tiny flour-dusted kitchen robot proudly presenting a lopsided loaf.

Procedural Pillow illustration, drawn at 3x and downscaled to 1024x1024.
Writes /output/entry.png by default, or a path given as the first argument.
No external assets, no network, fully deterministic.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

S = 3                 # supersample factor
W = 1024              # final size
CW = W * S            # canvas size


def pt(x, y):
    return (x * S, y * S)


def box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def smooth(pts, closed=True, samples=14):
    """Catmull-Rom spline through pts (in final-image coordinates)."""
    p = list(pts)
    if closed:
        ext = [p[-1]] + p + [p[0], p[1]]
    else:
        ext = [p[0]] + p + [p[-1]]
    out = []
    for i in range(len(ext) - 3):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x * S, y * S))
    if closed:
        out.append(out[0])
    else:
        out.append((p[-1][0] * S, p[-1][1] * S))
    return out


def blob(d, pts, fill, outline=None, width=0):
    poly = smooth(pts)
    d.polygon(poly, fill=fill)
    if outline:
        d.line(poly, fill=outline, width=int(width * S), joint="curve")
    return poly


def thick_line(d, pts, fill, width, closed=False):
    poly = smooth(pts, closed=closed, samples=10)
    d.line(poly, fill=fill, width=int(width * S), joint="curve")
    r = width * S / 2
    for (x, y) in (poly[0], poly[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def ellipse(d, cx, cy, rx, ry, fill, outline=None, width=0):
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), fill=fill,
              outline=outline, width=int(width * S) if width else 1)


def vgradient(top, bottom, height=CW):
    col = Image.new("RGB", (1, height))
    px = col.load()
    for y in range(height):
        t = y / max(1, height - 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return col.resize((CW, height))


def clipped_gradient(base, pts, top, bottom):
    """Fill a smooth blob with a vertical gradient."""
    mask = Image.new("L", (CW, CW), 0)
    ImageDraw.Draw(mask).polygon(smooth(pts), fill=255)
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * S), int(max(ys) * S)
    grad = vgradient(top, bottom, max(2, y1 - y0)).resize((CW, max(2, y1 - y0)))
    layer = Image.new("RGB", (CW, CW), bottom)
    layer.paste(grad, (0, y0))
    base.paste(layer, (0, 0), mask)
    return mask


def soft_shadow(base, cx, cy, rx, ry, alpha=90, blur=18):
    sh = Image.new("RGBA", (CW, CW), (0, 0, 0, 0))
    ellipse(ImageDraw.Draw(sh), cx, cy, rx, ry, (90, 45, 20, alpha))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur * S // 3)))


# palette
INK = (74, 44, 32)
CREAM = (255, 244, 222)
FLOUR = (255, 252, 244)
TEAL = (64, 160, 158)
TEAL_D = (38, 116, 118)
MINT = (196, 232, 216)
CORAL = (240, 110, 84)
CORAL_D = (205, 76, 56)
GOLD = (232, 164, 76)
CRUST = (196, 116, 44)
CRUST_D = (150, 78, 30)
WOOD = (168, 106, 62)
WOOD_D = (128, 76, 42)
PINK = (248, 164, 150)


def draw_background(img):
    img.paste(vgradient((252, 224, 178), (240, 186, 132)), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # arched window glow behind the pair, kept plain
    arch = [(212, 812), (212, 330), (300, 176), (512, 108), (724, 176),
            (812, 330), (812, 812)]
    blob(d, arch, (255, 238, 196, 255))
    blob(d, [(248, 812), (248, 348), (330, 206), (512, 146), (694, 206),
             (776, 348), (776, 812)], (255, 246, 214, 255))
    # window mullions, very light so they never compete
    for x in (408, 616):
        d.line([pt(x, 168), pt(x, 812)], fill=(238, 196, 140, 160),
               width=int(10 * S))
    d.line([pt(248, 470), pt(776, 470)], fill=(238, 196, 140, 120),
           width=int(8 * S))
    # sun disc low in the window, left
    ellipse(d, 330, 300, 58, 58, (255, 214, 130, 200))
    # wall shelf hints at the edges only
    for (x0, x1, y) in ((36, 196, 300), (828, 988, 262)):
        d.rounded_rectangle(box(x0, y, x1, y + 16), radius=8 * S,
                            fill=(196, 128, 78, 255))
    # two jars left, one plant right -- silhouettes, low contrast
    for (cx, h, col) in ((84, 74, (214, 150, 104)), (146, 96, (190, 128, 92))):
        d.rounded_rectangle(box(cx - 26, 300 - h, cx + 26, 300), radius=12 * S,
                            fill=col + (255,))
        d.rounded_rectangle(box(cx - 18, 300 - h - 14, cx + 18, 300 - h + 4),
                            radius=6 * S, fill=(160, 100, 64, 255))
    ellipse(d, 908, 214, 40, 34, (140, 178, 116, 255))
    ellipse(d, 874, 232, 30, 26, (124, 166, 102, 255))
    ellipse(d, 942, 234, 30, 26, (124, 166, 102, 255))
    d.polygon([pt(880, 262), pt(936, 262), pt(926, 300), pt(890, 300)],
              fill=(206, 116, 78, 255))
    # floor
    d.rectangle(box(0, 812, 1024, 1024), fill=(196, 130, 80, 255))
    d.rectangle(box(0, 812, 1024, 828), fill=(172, 108, 64, 255))
    for i, y in enumerate((862, 912, 968)):
        d.line([pt(0, y), pt(1024, y)], fill=(176, 112, 66, 200),
               width=int(5 * S))
    for x in (150, 430, 700, 920):
        d.line([pt(x, 830), pt(x - 60, 1024)], fill=(176, 112, 66, 140),
               width=int(5 * S))
    # rug
    ellipse(d, 512, 934, 330, 62, (226, 128, 96, 255))
    ellipse(d, 512, 934, 282, 48, (238, 158, 112, 255))
    ellipse(d, 512, 934, 226, 34, (246, 186, 132, 255))


def draw_stool(img):
    d = ImageDraw.Draw(img, "RGBA")
    soft_shadow(img, 500, 946, 240, 34, alpha=110)
    d = ImageDraw.Draw(img, "RGBA")
    # splayed legs
    for (x0, x1) in ((392, 348), (596, 644)):
        thick_line(d, [(x0, 796), ((x0 + x1) / 2, 872), (x1, 938)],
                   WOOD_D + (255,), 34)
    # rung
    thick_line(d, [(366, 886), (500, 900), (632, 886)], WOOD + (255,), 20)
    # seat
    blob(d, [(336, 772), (420, 748), (584, 748), (668, 772), (640, 806),
             (500, 822), (364, 806)], WOOD + (255,), WOOD_D + (255,), 5)
    blob(d, [(360, 770), (440, 754), (566, 754), (644, 770), (612, 788),
             (500, 798), (392, 788)], (196, 134, 84, 255))


def draw_robot_body(img):
    """Legs, torso, apron, head -- everything except the raised arms."""
    d = ImageDraw.Draw(img, "RGBA")
    # little legs braced wide on the stool seat, knees bent
    thick_line(d, [(452, 712), (408, 752), (392, 782)], TEAL_D + (255,), 40)
    thick_line(d, [(548, 712), (592, 748), (612, 778)], TEAL_D + (255,), 40)
    # shoes, toes pointing out
    blob(d, [(338, 782), (392, 766), (428, 780), (420, 802), (356, 804)],
         CORAL + (255,), CORAL_D + (255,), 4)
    blob(d, [(576, 776), (622, 762), (668, 780), (654, 802), (590, 800)],
         CORAL + (255,), CORAL_D + (255,), 4)
    ellipse(d, 372, 784, 20, 8, (255, 190, 160, 220))
    ellipse(d, 622, 780, 20, 8, (255, 190, 160, 220))

    # torso leaning back a touch (top shifted left of the hips)
    torso = [(404, 560), (470, 532), (556, 544), (596, 612), (584, 706),
             (512, 738), (424, 726), (388, 648)]
    clipped_gradient(img, torso, (96, 196, 190), (46, 138, 140))
    d = ImageDraw.Draw(img, "RGBA")
    d.line(smooth(torso), fill=TEAL_D + (255,), width=int(6 * S), joint="curve")
    # belly light
    blob(d, [(436, 580), (500, 562), (552, 596), (540, 668), (478, 692),
             (432, 644)], (140, 216, 204, 90))

    # apron
    apron = [(440, 586), (500, 574), (556, 588), (566, 684), (512, 714),
             (452, 700), (430, 640)]
    blob(d, apron, CREAM + (255,), (214, 186, 150, 255), 4)
    # apron straps + pocket
    thick_line(d, [(452, 592), (444, 556)], CREAM + (255,), 16)
    thick_line(d, [(548, 596), (548, 560)], CREAM + (255,), 16)
    d.rounded_rectangle(box(472, 648, 536, 696), radius=10 * S,
                        fill=(250, 232, 204, 255), outline=(214, 186, 150, 255),
                        width=int(4 * S))
    # flour handprint + smears on the apron
    ellipse(d, 470, 622, 17, 20, FLOUR + (235,))
    for dx, dy in ((-20, -18), (-7, -26), (7, -26), (19, -17)):
        ellipse(d, 470 + dx, 622 + dy, 6, 11, FLOUR + (235,))
    blob(d, [(516, 610), (548, 618), (542, 640), (514, 632)], FLOUR + (200,))
    ellipse(d, 500, 716, 30, 10, FLOUR + (160,))

    # neckerchief knot at the throat
    blob(d, [(452, 548), (500, 534), (548, 548), (524, 584), (500, 574),
             (474, 586)], CORAL + (255,), CORAL_D + (255,), 4)
    ellipse(d, 500, 556, 15, 13, CORAL_D + (255,))

    draw_head(img)


def draw_head(img):
    d = ImageDraw.Draw(img, "RGBA")
    # ear caps
    ellipse(d, 338, 498, 30, 40, CORAL + (255,), CORAL_D + (255,), 5)
    ellipse(d, 654, 480, 30, 40, CORAL + (255,), CORAL_D + (255,), 5)
    ellipse(d, 338, 498, 14, 22, (255, 178, 148, 255))
    ellipse(d, 654, 480, 14, 22, (255, 178, 148, 255))
    # head: big rounded dome, tilted up toward the loaf
    head = [(368, 486), (364, 404), (424, 344), (512, 330), (592, 364),
            (628, 436), (612, 512), (540, 556), (448, 552), (388, 528)]
    clipped_gradient(img, head, (238, 250, 240), (178, 222, 204))
    d = ImageDraw.Draw(img, "RGBA")
    d.line(smooth(head), fill=TEAL_D + (255,), width=int(6 * S), joint="curve")
    # face screen
    face = [(398, 474), (402, 410), (456, 372), (528, 366), (582, 398),
            (594, 458), (566, 514), (496, 532), (430, 518)]
    blob(d, face, (52, 74, 84, 255), (34, 52, 62, 255), 5)
    blob(d, [(424, 420), (470, 388), (528, 384), (500, 420), (448, 440)],
         (96, 128, 140, 120))
    # eyes looking up-right at the loaf, huge and earnest
    for (cx, cy) in ((462, 442), (540, 434)):
        ellipse(d, cx, cy, 27, 34, FLOUR + (255,))
        ellipse(d, cx + 9, cy - 12, 14, 18, (30, 36, 44, 255))
        ellipse(d, cx + 14, cy - 19, 6, 7, (255, 255, 255, 255))
        ellipse(d, cx + 3, cy - 4, 3, 4, (255, 255, 255, 220))
    # raised proud brows
    thick_line(d, [(430, 398), (462, 386), (494, 396)], FLOUR + (255,), 9)
    thick_line(d, [(510, 388), (542, 376), (572, 386)], FLOUR + (255,), 9)
    # open delighted smile
    blob(d, [(462, 484), (500, 476), (536, 482), (526, 514), (498, 524),
             (472, 512)], (120, 52, 48, 255))
    blob(d, [(480, 506), (502, 500), (522, 506), (510, 520), (490, 518)],
         (244, 130, 128, 255))
    thick_line(d, [(458, 482), (498, 472), (540, 480)], FLOUR + (255,), 8)
    # cheeks
    ellipse(d, 428, 488, 22, 13, PINK + (220,))
    ellipse(d, 572, 478, 22, 13, PINK + (220,))
    # flour dust: smudge across the screen corner + speckles on the shell
    blob(d, [(404, 508), (440, 496), (452, 516), (424, 530), (404, 524)],
         FLOUR + (225,))
    for (x, y, r) in ((396, 392, 9), (420, 362, 7), (600, 402, 8),
                      (614, 486, 10), (382, 452, 6), (566, 352, 6)):
        ellipse(d, x, y, r, r * 0.75, FLOUR + (210,))
    # tiny chef hat, knocked askew to the left, dusted with flour
    hat = [(356, 372), (330, 322), (356, 282), (402, 268), (436, 292),
           (452, 330), (444, 366), (402, 384)]
    blob(d, hat, FLOUR + (255,), (206, 196, 178, 255), 5)
    blob(d, [(344, 356), (392, 340), (446, 348), (442, 380), (398, 392),
             (352, 384)], (250, 240, 224, 255), (206, 196, 178, 255), 4)
    ellipse(d, 386, 306, 26, 16, (255, 255, 255, 255))
    ellipse(d, 414, 330, 18, 12, (240, 230, 212, 200))
    # antenna peeking behind the hat with a wheat-gold bulb
    thick_line(d, [(470, 338), (492, 300)], TEAL_D + (255,), 9)
    ellipse(d, 496, 292, 15, 15, GOLD + (255,), CRUST_D + (255,), 4)
    ellipse(d, 491, 287, 5, 5, (255, 236, 180, 255))


def draw_arms_and_board(img):
    """Raised arms, tilted board, gripping fingers. Loaf drawn after."""
    d = ImageDraw.Draw(img, "RGBA")
    # arms reaching up to the board underside, elbows bent with effort
    thick_line(d, [(412, 592), (340, 540), (322, 452)], TEAL + (255,), 42)
    thick_line(d, [(580, 580), (648, 520), (664, 438)], TEAL + (255,), 42)
    thick_line(d, [(412, 592), (340, 540), (322, 452)], TEAL_D + (255,), 42)
    # redraw inner arm colour leaving a rim
    thick_line(d, [(414, 588), (346, 538), (328, 458)], (84, 178, 174, 255), 30)
    thick_line(d, [(578, 576), (644, 518), (660, 444)], (84, 178, 174, 255), 30)
    # elbow joints
    ellipse(d, 340, 540, 24, 24, CORAL + (255,), CORAL_D + (255,), 4)
    ellipse(d, 648, 520, 24, 24, CORAL + (255,), CORAL_D + (255,), 4)
    # oven mitts under the board
    blob(d, [(288, 448), (318, 420), (356, 428), (360, 464), (330, 486),
             (296, 478)], CORAL + (255,), CORAL_D + (255,), 5)
    blob(d, [(628, 436), (658, 408), (696, 416), (700, 452), (670, 474),
             (636, 466)], CORAL + (255,), CORAL_D + (255,), 5)
    # flour on the mitts
    ellipse(d, 322, 448, 16, 11, FLOUR + (220,))
    ellipse(d, 662, 436, 16, 11, FLOUR + (220,))

    # tilted wooden board: left end low, right end high -- no, heavy side
    # sags: right end dips under the drooping half of the loaf
    board = [(282, 394), (470, 362), (748, 388), (756, 438), (560, 468),
             (296, 456)]
    blob(d, board, (196, 138, 84, 255), WOOD_D + (255,), 6)
    # board top face sheen + grain
    blob(d, [(262, 406), (480, 376), (790, 400), (700, 420), (420, 430),
             (282, 428)], (218, 164, 104, 255))
    for off in (0, 14, 28):
        thick_line(d, [(300, 414 + off), (520, 398 + off), (760, 412 + off)],
                   (176, 118, 68, 160), 5)
    # handle hole at the left tip
    ellipse(d, 282, 418, 13, 8, (140, 88, 48, 255))
    # fingers curled over the front edge of the board
    for fx in (306, 332, 358):
        blob(d, [(fx - 11, 446), (fx + 11, 444), (fx + 10, 472),
                 (fx - 8, 474)], CORAL + (255,), CORAL_D + (255,), 4)
    for fx in (578, 604, 630):
        blob(d, [(fx - 11, 440), (fx + 11, 438), (fx + 10, 466),
                 (fx - 8, 468)], CORAL + (255,), CORAL_D + (255,), 4)


def draw_loaf(img):
    d = ImageDraw.Draw(img, "RGBA")
    # soft contact shadow on the board
    ellipse(d, 500, 414, 205, 24, (120, 70, 34, 90))
    # THE LOAF: proud dome on the left, right half slumping and drooping
    # clean off the board edge like a melting tongue
    loaf = [(268, 398), (262, 316), (318, 238), (420, 188), (528, 196),
            (612, 252), (668, 330), (700, 412), (724, 492), (742, 556),
            (724, 606), (678, 618), (648, 576), (640, 500), (618, 442),
            (540, 420), (420, 414), (330, 410)]
    clipped_gradient(img, loaf, (246, 190, 104), (196, 112, 44))
    d = ImageDraw.Draw(img, "RGBA")
    d.line(smooth(loaf), fill=CRUST_D + (255,), width=int(7 * S), joint="curve")
    # glossy dome highlight
    blob(d, [(330, 300), (392, 232), (478, 214), (520, 244), (452, 292),
             (368, 330)], (255, 222, 150, 150))
    # darker baked patches low on the crust
    blob(d, [(300, 386), (380, 366), (440, 392), (400, 414), (322, 410)],
         (176, 96, 38, 215))
    blob(d, [(560, 380), (624, 396), (616, 424), (552, 414)],
         (176, 96, 38, 205))
    # the droop: stretchy fold lines + a drip about to fall
    thick_line(d, [(648, 452), (676, 520), (682, 584)], (172, 92, 36, 200), 9)
    thick_line(d, [(700, 446), (716, 516), (712, 578)], (172, 92, 36, 170), 8)
    blob(d, [(664, 592), (694, 590), (700, 628), (686, 660), (668, 640),
             (660, 614)], (222, 150, 72, 255), CRUST_D + (255,), 5)
    ellipse(d, 678, 618, 8, 14, (255, 220, 150, 220))
    # scoring slashes across the dome, pale crumb showing
    for (x0, y0, x1, y1) in ((348, 306, 428, 262), (428, 272, 512, 238),
                             (512, 262, 584, 300)):
        thick_line(d, [(x0, y0 + 7), ((x0 + x1) / 2, (y0 + y1) / 2 + 4),
                       (x1, y1 + 7)], (166, 88, 34, 255), 17)
        thick_line(d, [(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 3),
                       (x1, y1)], (255, 238, 196, 255), 14)
    # flour dusting settled on top
    for (x, y, rx, ry) in ((404, 226, 44, 14), (512, 230, 34, 11),
                           (334, 276, 26, 10), (596, 304, 22, 9)):
        ellipse(d, x, y, rx, ry, FLOUR + (105,))
    # a few seeds stuck to the crust
    for (x, y, a) in ((386, 344, 0.5), (470, 322, -0.4), (548, 350, 0.3),
                      (330, 360, -0.6), (610, 372, 0.6)):
        dx, dy = math.cos(a) * 13, math.sin(a) * 13
        thick_line(d, [(x - dx, y - dy), (x + dx, y + dy)],
                   (255, 226, 160, 255), 9)


def draw_props(img):
    d = ImageDraw.Draw(img, "RGBA")
    # flour sack slumped at the left, wheat sprig printed on it (no text)
    soft_shadow(img, 168, 928, 110, 24, alpha=90)
    d = ImageDraw.Draw(img, "RGBA")
    sack = [(92, 920), (84, 828), (116, 778), (172, 764), (224, 792),
            (240, 856), (232, 922)]
    blob(d, sack, (238, 220, 188, 255), (196, 168, 128, 255), 5)
    blob(d, [(104, 812), (160, 792), (222, 810), (214, 838), (160, 826),
             (112, 838)], (250, 238, 214, 255))
    ellipse(d, 164, 800, 52, 20, FLOUR + (255,))
    thick_line(d, [(164, 912), (164, 852)], (196, 150, 74, 255), 7)
    for i in range(4):
        y = 898 - i * 15
        thick_line(d, [(164, y), (140, y - 18)], (216, 170, 92, 255), 9)
        thick_line(d, [(164, y), (188, y - 18)], (216, 170, 92, 255), 9)
    # spilled flour + tiny footprints trailing to the stool
    ellipse(d, 262, 930, 56, 14, FLOUR + (200,))
    for (x, y) in ((330, 916), (384, 900), (438, 916)):
        ellipse(d, x, y, 17, 9, FLOUR + (170,))
    # rolling pin resting on the floor right
    soft_shadow(img, 836, 924, 130, 22, alpha=90)
    d = ImageDraw.Draw(img, "RGBA")
    thick_line(d, [(724, 902), (944, 884)], (222, 172, 112, 255), 46)
    thick_line(d, [(724, 902), (944, 884)], (196, 140, 84, 255), 46)
    thick_line(d, [(730, 898), (938, 880)], (232, 188, 130, 255), 34)
    thick_line(d, [(688, 906), (730, 902)], WOOD_D + (255,), 20)
    thick_line(d, [(938, 880), (980, 876)], WOOD_D + (255,), 20)
    ellipse(d, 820, 884, 40, 10, FLOUR + (190,))
    # drifting flour motes + proud sparkles around the loaf
    for (x, y, r) in ((236, 250, 7), (792, 300, 8), (826, 440, 6),
                      (196, 470, 6), (756, 168, 7), (300, 140, 6),
                      (872, 560, 6), (150, 620, 6)):
        ellipse(d, x, y, r, r, FLOUR + (215,))
    for (cx, cy, r) in ((818, 214, 26), (210, 348, 20), (866, 372, 17)):
        star = []
        for i in range(8):
            ang = i * math.pi / 4
            rad = r if i % 2 == 0 else r * 0.34
            star.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        d.polygon([pt(x, y) for x, y in star], fill=(255, 206, 96, 255))


def render():
    img = Image.new("RGBA", (CW, CW), (252, 224, 178, 255))
    draw_background(img)
    draw_stool(img)
    draw_robot_body(img)
    # arms, board and loaf ride high so the proud face stays fully visible
    raised = Image.new("RGBA", (CW, CW), (0, 0, 0, 0))
    draw_arms_and_board(raised)
    draw_loaf(raised)
    img.alpha_composite(raised, (0, -72 * S))
    draw_props(img)
    # gentle warm vignette
    vig = Image.new("L", (CW, CW), 0)
    ImageDraw.Draw(vig).ellipse(box(-260, -260, 1284, 1284), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(90 * S // 3))
    dark = Image.new("RGBA", (CW, CW), (96, 48, 24, 70))
    img.paste(Image.composite(img, dark, vig), (0, 0))
    return img.convert("RGB").resize((W, W), Image.LANCZOS)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    render().save(out, format="PNG", optimize=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
