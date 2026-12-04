"""Render Rep Harbor's original exercise diagrams. Requires Pillow and DejaVu Sans."""

import json
import math
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "exercise-images"
# Each view lists shoulder, hip, elbow, hand, knee and ankle.
# An optional extra leg lists knee and ankle for unilateral movements.
# Coordinates are in a 320 × 264 panel. The equipment is drawn independently.
DEMOS = [
    ("Leg Press", "press", "Set both feet flat on the plate.", "Press without snapping your knees straight.", "116,119 151,176 130,150 149,170 152,112 207,119", "116,119 151,176 130,150 149,170 200,133 249,89"),
    ("Leg Extension", "extension", "Line up your knees with the pivot.", "Straighten your knees and keep your hips seated.", "123,94 130,151 140,130 152,151 191,153 183,211", "123,94 130,151 140,130 152,151 191,153 248,155"),
    ("Squat", "backbar", "Set the bar on your upper back.", "Bend at the hips and knees; keep feet planted.", "158,83 152,151 140,111 153,81 154,197 155,239", "153,108 123,165 137,138 146,105 174,170 155,239"),
    ("Goblet Squat", "goblet", "Hold the weight in front of your chest.", "Sit down between your hips with heels planted.", "146,85 145,151 170,124 177,101 147,197 146,239", "148,117 122,169 175,151 183,132 173,177 146,239"),
    ("Hack Squat", "hack", "Set your shoulders under the pads.", "Lower on the rails, keeping feet on the platform.", "132,87 153,147 161,109 152,83 174,188 195,232", "156,120 179,180 182,148 175,119 207,176 195,232"),
    ("Bulgarian Split Squat", "splitbench", "Rest your rear foot on the bench.", "Lower your back knee while the front foot stays flat.", "157,85 153,150 154,121 157,151 188,190 199,239 113,183 91,189", "169,118 156,174 169,152 171,182 204,184 199,239 121,225 91,189"),
    ("Walking Lunge", "none", "Take a step forward and plant the whole foot.", "Lower into the lunge, then step through.", "155,83 154,149 160,118 160,151 188,181 211,239 128,193 116,239", "170,114 163,171 173,147 174,181 207,183 211,239 130,224 116,239"),
    ("Seated Leg Curl", "seatcurl", "Start with legs extended under the pads.", "Curl your heels down and back; keep thighs seated.", "122,94 127,151 142,130 161,145 191,152 248,154", "122,94 127,151 142,130 161,145 191,152 160,211"),
    ("Deadlift", "bar", "Start over the bar with it close to your shins.", "Stand tall with the bar close to your legs.", "166,151 117,178 173,186 175,222 159,192 153,239", "151,87 151,153 165,121 169,158 153,196 153,239"),
    ("Standing Leg Curl", "standcurl", "Brace on the machine with one leg supporting you.", "Bend the working knee to bring your heel back.", "150,86 144,149 174,109 191,101 147,194 142,236 153,195 157,239", "150,86 144,149 174,109 191,101 146,194 98,158 153,195 157,239"),
    ("Romanian Deadlift", "bar", "Start standing with the bar against your thighs.", "Hinge at the hips; keep a soft bend in your knees.", "148,86 147,151 164,122 169,157 150,198 149,239", "182,126 112,151 183,162 183,198 138,194 149,239"),
    ("Lying Leg Curl", "lyingcurl", "Lie face down with the roller above your heels.", "Curl your heels toward your hips.", "99,148 167,151 88,170 107,176 211,153 257,154", "99,148 167,151 88,170 107,176 211,153 219,99"),
    ("Hip Thrust", "hipbench", "Support your upper back and plant your feet.", "Lift your hips until your torso is level.", "97,152 153,207 127,174 154,195 206,194 223,239", "97,152 159,158 124,166 162,148 216,183 223,239"),
    ("Glute Bridge", "mat", "Lie back with knees bent and feet flat.", "Lift your hips while your shoulders stay down.", "104,222 168,225 130,230 155,230 203,181 226,239", "104,222 167,185 131,230 151,230 207,175 226,239"),
    ("Cable Kickback", "lowcable", "Attach the low cable to your working ankle.", "Move that leg back while keeping your hips square.", "182,92 159,151 204,117 224,109 148,194 144,235 166,196 171,239", "182,92 159,151 204,117 224,109 120,178 89,204 166,196 171,239"),
    ("Step-Up", "step", "Place your whole lead foot on the box.", "Drive through that foot to stand on the box.", "145,91 139,152 157,120 163,153 171,155 202,192 127,193 117,239", "201,43 201,105 217,76 216,108 197,150 202,192 178,150 173,192"),
    ("DB Bench Press", "benchdb", "Lower the dumbbells beside your chest.", "Press above the chest with wrists over elbows.", "112,156 178,158 146,182 146,146 220,193 228,239", "112,156 178,158 133,121 142,83 220,193 228,239"),
    ("Incline Chest Press", "inclinemachine", "Set the handles near your upper chest.", "Press up and forward along the machine's path.", "123,103 160,168 144,141 164,107 202,190 214,239", "123,103 160,168 163,100 203,90 202,190 214,239"),
    ("Pec Deck", "pec", "Open your arms with a slight elbow bend.", "Bring the handles together without shrugging.", "160,92 160,158 218,105 247,95 185,186 188,234", "160,92 160,158 179,105 165,119 185,186 188,234"),
    ("Barbell Bench Press", "benchbar", "Lower the bar toward your mid-to-lower chest.", "Press upward until your arms are extended.", "111,156 177,158 145,184 144,144 220,194 229,239", "111,156 177,158 128,119 138,81 220,194 229,239"),
    ("Incline DB Bench Press", "inclinedb", "Lower the dumbbells beside your upper chest.", "Press up while keeping your back on the bench.", "120,108 158,174 147,137 153,103 202,193 209,239", "120,108 158,174 141,78 155,44 202,193 209,239"),
    ("Push-Up", "mat", "Start with a straight line from shoulders to heels.", "Lower your chest while maintaining that line.", "108,145 177,174 112,193 113,239 218,196 266,231", "112,194 180,208 148,215 113,239 221,219 266,231"),
    ("Cable Fly", "fly", "Start with arms open and elbows slightly bent.", "Sweep the handles together in front of your chest.", "160,93 160,156 221,109 254,96 188,197 193,239", "160,93 160,156 178,106 164,124 188,197 193,239"),
    ("Lat Pulldown", "pulldown", "Reach for the bar with a wide grip.", "Pull toward your upper chest, elbows down.", "160,110 160,169 201,73 221,42 190,201 193,239", "160,110 160,169 213,143 213,102 190,201 193,239"),
    ("Chest-Supported Row", "chestbench", "Support your chest and let the weights hang.", "Pull your elbows back and keep your chest on the pad.", "191,101 153,165 200,139 204,177 121,199 117,239", "191,101 153,165 155,108 173,137 121,199 117,239"),
    ("Machine High Row", "highrow", "Start with your arms reaching up and forward.", "Drive your elbows down and back toward your ribs.", "147,104 143,167 176,85 211,67 180,190 185,239", "147,104 143,167 128,141 164,120 180,190 185,239"),
    ("Seated Cable Row", "rowcable", "Reach forward without rounding your back.", "Pull toward your lower ribs without rocking.", "126,119 119,181 162,139 198,149 184,165 239,189", "118,117 119,181 105,151 141,154 184,165 239,189"),
    ("Pull-Up", "pullup", "Hang with your arms extended.", "Pull until your chin clears the bar.", "160,115 160,174 200,80 213,41 177,211 181,245", "160,50 160,115 209,82 213,41 178,157 182,192"),
    ("One-Arm DB Row", "onebench", "Brace on the bench and let the dumbbell hang.", "Pull the dumbbell toward your hip, torso steady.", "177,129 112,144 170,165 167,202 121,192 122,239", "177,129 112,144 138,122 142,159 121,192 122,239"),
    ("Lateral Raise", "frontdb", "Start with dumbbells at your sides.", "Raise out to the sides to about shoulder height.", "160,87 160,151 190,119 196,153 176,197 183,239", "160,87 160,151 215,94 253,92 176,197 183,239"),
    ("DB Shoulder Press", "frontdb", "Start with dumbbells at shoulder height.", "Press up without leaning back.", "160,99 160,156 211,119 211,84 176,197 183,239", "160,99 160,156 189,65 187,29 176,197 183,239"),
    ("Machine Shoulder Press", "frontmachine", "Set the handles slightly above shoulder level.", "Press overhead while staying against the pad.", "160,101 160,167 208,123 208,89 185,199 190,239", "160,101 160,167 194,65 194,32 185,199 190,239"),
    ("Barbell Overhead Press", "bar", "Start with the bar at the front of your shoulders.", "Press overhead and finish over your midfoot.", "150,94 150,156 177,126 169,94 152,200 151,239", "150,94 150,156 152,65 151,30 152,200 151,239"),
    ("Front Raise", "db", "Start with the weight in front of your thighs.", "Raise it in front of you to shoulder height.", "143,87 143,151 156,121 162,155 146,197 146,239", "143,87 143,151 184,93 224,89 146,197 146,239"),
    ("Reverse Pec Deck", "reversepec", "Face the pad and start with handles in front.", "Move your arms outward while keeping your chest supported.", "160,92 160,158 178,104 164,119 185,186 188,234", "160,92 160,158 216,105 245,94 185,186 188,234"),
    ("Face Pull", "facecable", "Reach toward the rope at face height.", "Pull toward your face, hands beside your head.", "143,89 141,152 185,89 222,88 147,197 152,239", "143,89 141,152 163,110 155,78 147,197 152,239"),
    ("Bent-Over Rear Delt Fly", "rear-fly", "Hinge forward and let the weights hang.", "Raise both arms out, keeping your torso steady.", "176,115 129,151 175,147 178,180 142,194 145,239", "176,115 129,151 208,117 243,111 142,194 145,239"),
    ("DB Curl", "db", "Let the dumbbell hang with palm facing forward.", "Curl by bending the elbow; keep your upper arm still.", "145,88 144,152 153,124 156,157 145,196 147,239", "145,88 144,152 153,124 169,98 145,196 147,239"),
    ("Hammer Curl", "hammer", "Hold the dumbbell with your thumb pointing forward.", "Curl with the thumb up and keep the elbow still.", "145,88 144,152 153,124 156,157 145,196 147,239", "145,88 144,152 153,124 174,101 145,196 147,239"),
    ("Preacher Curl", "preacher", "Rest your upper arm on the angled pad.", "Curl while maintaining contact with the pad.", "126,91 118,158 161,127 189,159 153,185 162,239", "126,91 118,158 161,127 155,93 153,185 162,239"),
    ("EZ-Bar Curl", "ez", "Stand tall with the EZ bar in front of your thighs.", "Curl the bar without swinging your shoulders.", "145,88 144,152 153,124 156,157 145,196 147,239", "145,88 144,152 153,124 169,98 145,196 147,239"),
    ("Cable Curl", "handlow", "Face the low pulley with elbows by your sides.", "Curl the handle while keeping your elbows steady.", "145,88 144,152 153,124 163,158 145,196 147,239", "145,88 144,152 153,124 170,98 145,196 147,239"),
    ("Incline DB Curl", "inclinedb", "Sit against the incline bench and let your arms hang.", "Curl without bringing your upper arm forward.", "120,108 158,174 126,145 128,181 202,193 209,239", "120,108 158,174 126,145 151,119 202,193 209,239"),
    ("Triceps Pushdown", "handhigh", "Keep your elbows by your sides and grip the handle.", "Straighten your elbows toward the floor.", "137,89 131,151 146,125 181,123 134,193 137,239", "137,89 131,151 146,125 153,163 134,193 137,239"),
    ("Triceps Dip Machine", "dip", "Sit tall with the handles near your hips.", "Press the handles down while keeping your shoulders steady.", "138,96 138,163 123,132 147,149 188,187 199,239", "138,96 138,163 136,132 146,168 188,187 199,239"),
    ("Overhead Cable Extension", "behindcable", "Face away from the pulley with hands behind your head.", "Straighten your elbows overhead without flaring them.", "161,99 144,158 177,69 151,83 172,197 188,239 125,198 113,239", "161,99 144,158 177,69 196,41 172,197 188,239 125,198 113,239"),
    ("Skull Crusher", "skull", "Hold the EZ bar above your shoulders while lying down.", "Bend at the elbows to lower the bar behind your forehead.", "113,155 178,157 113,118 113,82 219,192 230,239", "113,155 178,157 113,118 89,139 219,192 230,239"),
    ("Close-Grip Bench Press", "benchclose", "Lower with hands roughly shoulder-width apart.", "Press upward with elbows closer to your sides.", "111,156 177,158 143,176 148,144 219,193 230,239", "111,156 177,158 128,119 139,81 219,193 230,239"),
    ("Calf Raise", "calf", "Stand on the edge with heels lowered under control.", "Rise onto the balls of both feet.", "149,92 148,157 169,123 190,116 149,197 147,236", "148,77 148,142 169,111 190,116 149,182 149,219"),
    ("Seated Calf Raise", "seatedcalf", "Set the pad above the knees with heels lowered.", "Raise your heels while your thighs stay under the pad.", "126,104 130,166 151,134 176,152 189,169 183,232", "126,104 130,166 151,134 176,152 190,155 184,215"),
    ("Standing Calf Raise", "calfmachine", "Place your shoulders under the machine pads.", "Lift your heels while keeping knees nearly straight.", "149,88 149,153 164,121 171,92 150,195 149,236", "149,74 149,140 164,107 171,78 150,181 150,219"),
    ("Single-Leg Calf Raise", "calf", "Balance on one foot with your free foot lifted.", "Raise the working heel without rolling the ankle.", "149,92 148,157 169,123 190,116 149,197 147,236 123,193 110,173", "148,77 148,142 169,111 190,116 149,182 149,219 123,175 109,155"),
    ("Cable Crunch", "handhigh", "Kneel with the rope close to your head.", "Curl your ribs toward your hips, keeping the rope in place.", "147,118 140,176 172,138 155,112 170,231 119,238", "179,170 140,176 198,188 185,153 170,231 119,238"),
    ("Hanging Knee Raise", "pullupside", "Hang from the bar with legs down.", "Curl upward and bring bent knees toward your chest.", "145,112 145,174 146,75 146,40 145,211 147,245", "145,112 151,170 146,75 146,40 199,145 192,193"),
    ("Reverse Crunch", "mat", "Lie down with hips and knees bent.", "Curl your pelvis up and bring knees toward your chest.", "99,223 166,225 125,230 154,231 170,165 219,168", "99,223 164,197 125,230 154,231 142,157 190,153"),
    ("Ab Wheel Rollout", "wheel", "Kneel with the wheel below your shoulders.", "Roll forward as far as you can keep your trunk braced.", "166,145 122,170 176,183 187,225 137,232 96,239", "196,176 145,195 224,197 257,225 137,232 96,239"),
]

NAVY = "#122d43"
TEAL = "#087a70"
MUTED = "#657d8c"
STEEL = "#809aab"
LOAD = "#415866"
LOAD_EDGE = "#2d414c"
LOAD_FAR = "#a7b8c1"
METAL = "#718b98"
PANEL = "#edf5f9"
FINISH_PANEL = "#eff9f5"
MOTION = "#1454ad"
WHITE = "#ffffff"
SHIRT = "#2a5276"
SHIRT_LIGHT = "#497395"
PANTS = "#137c72"
FAR_PANTS = "#4a716d"
SKIN = "#c78561"
SKIN_SHADOW = "#a46d57"
HAIR = "#303648"
SCALE = 2
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def points(encoded):
    return [tuple(map(int, item.split(","))) for item in encoded.split()]


class Panel:
    def __init__(self, image, offset, *, artwork=False):
        self.draw = ImageDraw.Draw(image)
        self.offset = offset
        self.artwork = artwork

    def xy(self, point):
        x, y = point
        if self.artwork:
            y = y * .89 + 26
        return ((x + self.offset) * SCALE, y * SCALE)

    def line(self, *path, fill=STEEL, width=5):
        self.draw.line([self.xy(point) for point in path], fill, width * SCALE, joint="curve")

    def dot(self, point, radius, fill, outline=None):
        x, y = self.xy(point)
        r = radius * SCALE
        self.draw.ellipse((x-r, y-r, x+r, y+r), fill, outline, 2 * SCALE if outline else 1)

    def text(self, point, message, size, fill=NAVY):
        self.draw.text(self.xy(point), message, fill, font=ImageFont.truetype(FONT, size * SCALE))

    def shape(self, path, fill, outline=None):
        self.draw.polygon([self.xy(point) for point in path], fill, outline, SCALE if outline else 1)

    def fill(self, left, right, color):
        self.draw.rectangle((*self.xy(left), *self.xy(right)), fill=color)

    def arrow(self, start, end):
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.hypot(dx, dy)
        if length < 12:
            return
        ux, uy = dx / length, dy / length
        tip = end
        base = (tip[0] - ux * 10, tip[1] - uy * 10)
        left = (base[0] - uy * 5, base[1] + ux * 5)
        right = (base[0] + uy * 5, base[1] - ux * 5)
        self.line(start, base, fill=WHITE, width=6)
        self.line(start, base, fill=MOTION, width=3)
        triangle = [self.xy(point) for point in (tip, left, right)]
        self.draw.polygon(triangle, fill=MOTION, outline=WHITE, width=SCALE)

    def bench(self, left, right, base_y=240):
        self.line(left, right, fill=MUTED, width=9)
        for x, y in (left, right):
            if y < base_y:
                self.line((x, y), (x, base_y), width=3)


def equipment(p, kind, name, joints):
    shoulder, hip, elbow, hand, knee, ankle, *_ = joints
    if kind in ("benchdb", "benchbar", "benchclose", "skull", "lyingcurl"):
        p.bench((76, 168), (219 if kind == "lyingcurl" else 189, 168))
    if kind in ("inclinemachine", "inclinedb"):
        p.bench((96, 90), (151, 180))
        p.bench((151, 180), (189, 180))
    if kind in ("pec", "reversepec", "extension", "seatcurl", "seatedcalf", "dip", "frontmachine", "highrow", "pulldown"):
        p.bench((108, 173), (180, 173))
    if kind == "press":
        p.bench((99, 98), (146, 181), 217)
        p.bench((146, 181), (176, 181), 217)
        p.line((177, 206), (269, 126), width=3)
        p.line((ankle[0]-9, ankle[1]-23), (ankle[0]+19, ankle[1]+24), fill=MUTED, width=8)
    if kind == "hack":
        p.line((107, 59), (183, 205), width=4)
        p.line((128, 61), (211, 210), width=3)
        p.line((shoulder[0]-18, shoulder[1]-5), (shoulder[0]+12, shoulder[1]-14), fill=MUTED, width=7)
        p.line((173, 243), (225, 243), width=8)
    if kind == "splitbench":
        p.bench((52, 198), (102, 198))
    if kind == "hipbench":
        p.bench((60, 162), (112, 162))
    if kind == "chestbench":
        p.bench((147, 157), (192, 112))
    if kind == "onebench":
        p.bench((180, 181), (248, 181))
        p.line((shoulder[0]+9, shoulder[1]+4), (221, 176), fill=MUTED, width=6)
    if kind == "step":
        p.line((178, 199), (247, 199), (247, 240), width=7)
        p.line((178, 199), (178, 240), width=6)
    if kind == "rowcable":
        p.bench((94, 191), (152, 191))
        p.line((149, 212), (259, 212), width=4)
        p.line((232, 167), (250, 202), fill=MUTED, width=7)
    if kind in ("frontmachine", "dip"):
        p.line((109, 72), (109, 237), width=4)
        p.line((123, 105), (123, 167), fill=MUTED, width=8)
        for x in ({hand[0], 320-hand[0]} if kind == "frontmachine" else {hand[0]}):
            p.line((x-10, hand[1]), (x+10, hand[1]), fill=LOAD, width=4)
    if kind == "mat":
        p.line((65, 244), (279, 244), width=4)
    if kind == "preacher":
        p.bench((96, 167), (139, 167))
        p.line((137, 114), (184, 152), fill=MUTED, width=8)
        p.line((171, 143), (171, 238), width=4)
    if kind in ("extension", "seatcurl", "lyingcurl", "standcurl"):
        shin = direction(knee, ankle)
        side = (-shin[1], shin[0])
        roller = move(ankle, side, -8 if kind in ("extension", "lyingcurl") else 8)
        pivot = move(knee, side, -5 if kind in ("extension", "lyingcurl") else 5)
        p.line(pivot, roller, fill=STEEL, width=4)
        p.dot(pivot, 5, METAL, LOAD_EDGE)
        p.dot(roller, 7, LOAD, LOAD_EDGE)
    if kind in ("calf", "seatedcalf", "calfmachine"):
        p.line((154, 237), (204, 237), (204, 244), width=7)
    if kind == "seatedcalf":
        p.line((170, knee[1]-11), (208, knee[1]-11), fill=MUTED, width=8)
    if kind == "calfmachine":
        p.line((218, 57), (218, 241), width=5)
        p.line((130, shoulder[1]-11), (181, shoulder[1]-11), fill=MUTED, width=7)
    if kind in ("calf", "standcurl"):
        p.line((192, 104), (192, 240), width=4)
    if kind in ("lowcable", "handlow", "rowcable", "handhigh", "facecable", "behindcable", "inclinemachine", "highrow"):
        anchor_x = 92 if kind == "behindcable" else 260
        anchor_y = {"lowcable": 226, "handlow": 224, "rowcable": 144, "facecable": 81, "inclinemachine": 64, "highrow": 63}.get(kind, 42)
        p.line((anchor_x, 37), (anchor_x, 242), width=3)
        p.dot((anchor_x, anchor_y), 6, PANEL, STEEL)
        end = ankle if kind == "lowcable" else hand
        anchor = (anchor_x, anchor_y)
        if kind == "lowcable":
            p.line(anchor, end, fill=METAL, width=2)
            p.line((end[0]-4, end[1]-3), (end[0]+4, end[1]+2), fill=LOAD, width=4)
        elif kind in ("inclinemachine", "highrow"):
            p.line(anchor, end, fill=MUTED, width=5)
            p.dot(end, 5, LOAD)
        else:
            cable_grip(p, anchor, end, rope=name in {"Face Pull", "Cable Crunch", "Overhead Cable Extension"})
    if kind in ("pec", "reversepec", "fly"):
        p.line((46, 71), (46, 242), width=4)
        p.line((274, 71), (274, 242), width=4)
        if kind == "fly":
            cable_grip(p, (274, 86), hand)
            cable_grip(p, (46, 86), (320-hand[0], hand[1]))
        else:
            p.line((274, 86), hand, fill=MUTED, width=4)
            p.line((46, 86), (320-hand[0], hand[1]), fill=MUTED, width=4)
            p.dot(hand, 5, LOAD)
            p.dot((320-hand[0], hand[1]), 5, LOAD)
    if kind in ("pullup", "pullupside"):
        p.line((72, 41), (248, 41), fill=MUTED, width=7)
        p.line((73, 41), (73, 242), width=4)
    if kind == "pulldown":
        p.line((88, 36), (88, 242), width=4)
        p.line((88, 36), (160, 36), width=4)
        p.line((160, 36), (160, hand[1]), fill=METAL, width=2)
        p.line((320-hand[0]-8, hand[1]), (hand[0]+8, hand[1]), fill=MUTED, width=6)
    if kind == "wheel":
        wheel = (hand[0], 235)
        p.dot(wheel, 12, LOAD_EDGE)
        p.dot(wheel, 8, METAL)
        p.line(hand, wheel, fill=LOAD_EDGE, width=4)
        p.dot(wheel, 3, WHITE)


FRONT = {"pec", "reversepec", "fly", "pulldown", "pullup", "frontdb", "frontmachine"}
BAR = {"bar", "ez", "benchbar", "benchclose", "skull", "backbar", "hipbench"}
DUMBBELL = {"db", "hammer", "benchdb", "inclinedb", "frontdb", "chestbench", "onebench", "preacher", "rear-fly"}


def direction(start, end):
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length else (0, -1)


def move(point, vector, distance):
    return (point[0] + vector[0] * distance, point[1] + vector[1] * distance)


def mix(start, end, amount):
    return (start[0] + (end[0] - start[0]) * amount, start[1] + (end[1] - start[1]) * amount)


def cable_grip(p, anchor, hand, rope=False):
    towards = direction(hand, anchor)
    side = (-towards[1], towards[0])
    clip = move(hand, towards, 10 if rope else 8)
    p.line(anchor, clip, fill=METAL, width=2)
    if rope:
        for sign in (-1, 1):
            end = move(move(hand, towards, -1), side, 4 * sign)
            p.line(clip, end, fill=LOAD, width=3)
            p.dot(end, 2.5, LOAD_EDGE)
    else:
        ends = [move(hand, side, 5), move(hand, side, -5)]
        p.line(ends[0], clip, ends[1], fill=LOAD, width=2)
        p.line(*ends, fill=LOAD_EDGE, width=4)


def dumbbell(p, grip, axis, size):
    side = (-axis[1], axis[0])
    p.line(move(grip, axis, -size), move(grip, axis, size), fill=METAL, width=3)
    # Compact hex heads leave the handle and grip visible at phone size.
    for offset in (-size, size):
        center = move(grip, axis, offset)
        shape = [move(move(center, axis, x), side, y)
                 for x, y in [(-3.5, -3), (-1.5, -5), (1.5, -5),
                              (3.5, -3), (3.5, 3), (1.5, 5), (-1.5, 5), (-3.5, 3)]]
        p.shape(shape, LOAD, LOAD_EDGE)
        p.line(move(move(center, axis, -1), side, -2.5),
               move(move(center, axis, 1), side, -2.5), fill=METAL, width=1)


def kettlebell(p, grip):
    x, y = grip
    p.line((x-7, y+9), (x-5, y-3), (x+5, y-3), (x+7, y+9), fill=LOAD_EDGE, width=4)
    p.dot((x, y+13), 9, LOAD, LOAD_EDGE)
    p.line((x-5, y+20), (x+5, y+20), fill=LOAD_EDGE, width=2)


def barbell(p, center, kind, name):
    # Side views foreshorten the shaft. The near round plate stays clear of the grip.
    axis = (-.92, .39) if kind == "backbar" else (.94, -.34)
    radius = 18 if name in {"Deadlift", "Romanian Deadlift"} else 9 if kind in {"ez", "skull"} else 12
    if name == "Deadlift":
        axis = (.94, .34)
    near = move(center, axis, radius + 8)
    far = move(center, axis, -12)
    if kind in {"backbar", "hipbench"}:
        # From this angle the athlete hides the far plate.
        far = center
    else:
        p.dot(far, radius * .72, LOAD_FAR, METAL)
    if kind in {"ez", "skull"}:
        turn = (-axis[1], axis[0])
        p.line(far, move(move(center, axis, -6), turn, 2), move(move(center, axis, 6), turn, -2),
               near, fill=METAL, width=3)
    else:
        p.line(far, near, fill=METAL, width=4)
    p.dot(near, radius, LOAD, LOAD_EDGE)
    p.dot(near, radius * .75, LOAD, METAL)
    p.dot(near, 3, WHITE, METAL)


def tapered_limb(p, start, end, radii, fill):
    axis = direction(start, end)
    side = (-axis[1], axis[0])
    contour = [(mix(start, end, i / (len(radii) - 1)), radius) for i, radius in enumerate(radii)]
    p.shape(
        [move(point, side, radius) for point, radius in contour]
        + [move(point, side, -radius) for point, radius in reversed(contour)],
        fill,
    )
    p.dot(end, radii[-1], fill)


def arm(p, shoulder, elbow, hand, distant=False):
    skin = SKIN_SHADOW if distant else SKIN
    sleeve = mix(shoulder, elbow, .42)
    tapered_limb(p, shoulder, elbow, (6.5, 6.8, 4.9), skin)
    tapered_limb(p, elbow, hand, (4.9, 5.2, 3.4), skin)
    p.dot(shoulder, 7, NAVY if distant else SHIRT)
    tapered_limb(p, shoulder, sleeve, (6.9, 7.3, 6.3), NAVY if distant else SHIRT)
    p.dot(hand, 4.6, skin)
    p.dot(move(hand, direction(hand, elbow), 2), 3, skin)


def shoe(p, ankle, toe):
    along = direction(ankle, toe)
    side = (-along[1], along[0])
    heel = move(ankle, along, -4)
    p.shape(
        [move(heel, side, -3), move(mix(ankle, toe, .42), side, -3),
         move(mix(ankle, toe, .77), side, -1.5), toe,
         move(toe, side, 3), move(heel, side, 3)],
        NAVY,
    )
    p.line(move(heel, side, 3), move(toe, side, 3), fill=WHITE, width=1)


def leg(p, hip, knee, ankle, toe, distant=False):
    fabric = FAR_PANTS if distant else PANTS
    tapered_limb(p, hip, knee, (9.5, 9, 6.4), fabric)
    tapered_limb(p, knee, ankle, (6.4, 7.2, 3.7), fabric)
    p.line(mix(knee, ankle, .14), mix(knee, ankle, .73), fill=FAR_PANTS if not distant else MUTED, width=1)
    shoe(p, ankle, toe)


def torso(p, shoulder, hip, frontal):
    axis = direction(shoulder, hip)
    side = (-axis[1], axis[0])
    widths = (22, 20, 14, 16) if frontal else (9, 12, 8, 10)
    centers = [move(shoulder, axis, -3), mix(shoulder, hip, .25),
               mix(shoulder, hip, .64), move(hip, axis, 4)]
    p.shape([move(point, side, width) for point, width in zip(centers, widths)]
            + [move(point, side, -width) for point, width in reversed(list(zip(centers, widths)))],
            SHIRT, NAVY)
    p.line(move(centers[1], side, widths[1] - 3), move(centers[2], side, widths[2] - 3),
           move(centers[3], side, widths[3] - 3), fill=SHIRT_LIGHT, width=2)
    p.line(move(centers[3], side, widths[3] - 1), move(centers[3], side, 1 - widths[3]),
           fill=NAVY, width=2)


def draw_head(p, shoulder, hip, frontal, kind, name):
    # Rotate the profile with the posture so the neck stays aligned on a bench or hinge.
    up = (0, -1) if frontal else direction(hip, shoulder)
    forward = (-up[1], up[0])
    if kind == "lyingcurl" or name == "Push-Up":
        forward = (-forward[0], -forward[1])
    center = move(shoulder, up, 21)

    def profile(x, y):
        return move(move(center, forward, x), up, y)

    p.line(shoulder, move(center, up, -8), fill=SKIN_SHADOW, width=7)
    if frontal:
        p.shape([profile(x, y) for x, y in
                 [(-9, 11), (-5, 14), (6, 14), (10, 9), (10, 0), (8, -8),
                  (4, -12), (-4, -12), (-8, -8), (-10, 0)]], SKIN, NAVY)
        p.shape([profile(x, y) for x, y in
                 [(-10, 1), (-10, 9), (-5, 14), (6, 14), (10, 9), (10, 2),
                  (5, 7), (-3, 7)]], HAIR)
        if kind != "reversepec":
            for x in (-4, 4):
                p.dot(profile(x, 0), 1.1, NAVY)
            p.line(profile(-3, -6), profile(3, -6), fill=SKIN_SHADOW, width=1)
        return

    p.shape([profile(x, y) for x, y in
             [(-9, 8), (-5, 13), (4, 13), (9, 9), (10, 4), (10, 1), (13, -2),
              (10, -4), (9, -8), (6, -12), (-1, -12), (-7, -8), (-10, -1)]], SKIN, NAVY)
    p.shape([profile(x, y) for x, y in
             [(-10, -3), (-10, 8), (-5, 13), (4, 13), (9, 9), (6, 7),
              (1, 8), (-3, 5), (-5, 0), (-6, -3)]], HAIR)
    p.dot(profile(7, 1), 1.1, NAVY)


def figure(p, kind, name, joints):
    shoulder, hip, elbow, hand, knee, ankle, *extra = joints
    frontal = kind in FRONT
    if kind == "rear-fly":
        # An oblique view keeps the hip hinge and both dumbbell paths visible.
        far_shoulder = (shoulder[0]-9, shoulder[1]-4)
        far_elbow = (2*far_shoulder[0]-elbow[0], elbow[1]-11)
        far_hand = (2*far_shoulder[0]-hand[0], hand[1]-14)
        arm(p, far_shoulder, far_elbow, far_hand, True)
        dumbbell(p, far_hand, (.92, -.39), 8)
        p.dot(far_hand, 3.8, SKIN_SHADOW)
        leg(p, hip, (knee[0]-12, knee[1]-2), (ankle[0]-13, ankle[1]-4),
            (ankle[0], ankle[1]+1), True)
    if frontal:
        arm(p, (136, shoulder[1]), (320-elbow[0], elbow[1]), (320-hand[0], hand[1]), True)
        leg(p, (148, hip[1]), (320-knee[0], knee[1]), (320-ankle[0], ankle[1]),
            (307-ankle[0], ankle[1]+4), True)
        near_shoulder, near_hip = (184, shoulder[1]), (172, hip[1])
        toe = (ankle[0]+13, ankle[1]+4)
    else:
        near_shoulder, near_hip = shoulder, hip
        if extra:
            rear_knee, rear_ankle = extra
            leg(p, hip, rear_knee, rear_ankle, (rear_ankle[0]+11, min(246, rear_ankle[1]+5)), True)
        dx, dy = (12, 12) if kind not in ("lyingcurl", "chestbench", "pullupside") else (-11, 8)
        if kind in ("calf", "seatedcalf", "calfmachine"):
            dx, dy = 19, 235-ankle[1]
        toe = (ankle[0]+dx, min(244, ankle[1]+dy))
    leg(p, near_hip, knee, ankle, toe)
    torso(p, shoulder, hip, frontal)
    draw_head(p, shoulder, hip, frontal, kind, name)
    arm(p, near_shoulder, elbow, hand)
    if kind in BAR:
        grip = (shoulder[0]-7, shoulder[1]-4) if kind == "backbar" else hand
        barbell(p, grip, kind, name)
        if kind == "hipbench":
            p.line((hand[0]-6, hand[1]+3), (hand[0]+5, hand[1]-4), fill=LOAD_EDGE, width=4)
        p.dot(hand, 4, SKIN)
    elif kind == "goblet":
        kettlebell(p, hand)
        p.dot(hand, 4, SKIN)
    elif kind in DUMBBELL:
        axis = (.92, -.39)
        if frontal:
            axis = (1, 0)
        elif kind == "hammer":
            forearm = direction(elbow, hand)
            axis = (-forearm[1], forearm[0])
        dumbbell(p, hand, axis, 8 if kind in {"frontdb", "db", "hammer", "preacher"} else 10)
        p.dot(hand, 3.8, SKIN)
        if frontal:
            other = (320-hand[0], hand[1])
            dumbbell(p, other, axis, 8)
            p.dot(other, 3.8, SKIN_SHADOW)


def annotate_motion(panel, kind, name, start, finish):
    # Follow the working joint rather than moving a planted hand or foot.
    if kind in {"press", "extension", "seatcurl", "lyingcurl", "standcurl", "lowcable", "calf", "seatedcalf", "calfmachine"}:
        joint = 5  # ankle or foot plate
    elif kind in {"backbar", "goblet", "hack", "splitbench", "hipbench", "step", "pullup", "none"} or name == "Glute Bridge":
        joint = 1  # hips
    elif name in {"Hanging Knee Raise", "Reverse Crunch"}:
        joint = 4
    elif name in {"Push-Up", "Cable Crunch"}:
        joint = 0
    else:
        joint = 3  # working hand or loaded handle

    first, last = start[joint], finish[joint]
    if math.dist(first, last) < 12:
        return
    travel = direction(first, last)
    normal = (-travel[1], travel[0])
    center = mix(first, last, .5)
    half_length = min(25, math.dist(first, last) / 2)
    clearance = 47 if kind in BAR else 37
    shoulder, hip, elbow, hand, knee, ankle, *extra = finish
    body = list(finish)
    body.extend(mix(a, b, .5) for a, b in
                [(shoulder, hip), (shoulder, elbow), (elbow, hand), (hip, knee), (knee, ankle)])
    up = (0, -1) if kind in FRONT else direction(hip, shoulder)
    body.append(move(shoulder, up, 21))
    if kind in FRONT:
        body.extend((320-x, y) for x, y in tuple(body))
    for offset in (clearance, clearance + 14, clearance + 28):
        candidates = []
        for side in (-1, 1):
            middle = move(center, normal, side * offset)
            start_arrow = move(middle, travel, -half_length)
            end_arrow = move(middle, travel, half_length)
            if not all(14 <= x <= 306 and 28 <= y <= 240 for x, y in (start_arrow, end_arrow)):
                continue
            distance = min(math.dist(point, joint_pos) for point in (start_arrow, middle, end_arrow)
                           for joint_pos in body)
            if distance >= 21:
                candidates.append((distance, start_arrow, end_arrow))
        if candidates:
            _, start_arrow, end_arrow = max(candidates)
            panel.arrow(start_arrow, end_arrow)
            break


def render():
    html = (ROOT / "index.html").read_text()
    built_in = set(re.findall(r'"([^"]+)"', html.split("const BASE_MENU=")[1].split("const startWeights")[0]))
    catalog = {}
    for name, kind, start_cue, finish_cue, first, second in DEMOS:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        file = f"{slug}.webp"
        image = Image.new("RGB", (640*SCALE, 264*SCALE), PANEL)
        start, finish = points(first), points(second)
        for phase, joints in enumerate((start, finish)):
            panel = Panel(image, phase * 320)
            if phase:
                panel.fill((0, 0), (319, 263), FINISH_PANEL)
            art = Panel(image, phase * 320, artwork=True)
            art.line((22, 248), (298, 248), width=2)
            equipment(art, kind, name, joints)
            figure(art, kind, name, joints)
            if phase:
                annotate_motion(art, kind, name, start, finish)
            panel.fill((0, 0), (319, 25), TEAL if phase else NAVY)
            panel.text((12, 4), ("START", "FINISH")[phase], 15, WHITE)
        Panel(image, 0).line((319, 0), (319, 264), fill=WHITE, width=2)
        image.save(ASSETS / file, "WEBP", quality=83, method=6)
        catalog[name] = {"file": f"exercise-images/{file}", "label": name, "start": start_cue, "finish": finish_cue}
    if built_in != set(catalog) or len(DEMOS) != len(catalog):
        raise SystemExit(f"Catalog differs from built-in menu: {built_in ^ set(catalog)}")
    (ASSETS / "catalog.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    render()
