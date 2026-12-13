"""Generates permitted synthetic example screenshots for the demo/test suite.

These are programmatically drawn mockups (not scraped from any real site),
so they are safe to redistribute with the project, per the submission
checklist's "at least five permitted example screenshots" requirement.
Run:  python data/examples/generate_examples.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

NAVY = (30, 51, 102)
WHITE = (255, 255, 255)
GRAY_BORDER = (200, 200, 200)
PALE_TEXT = (210, 210, 215)
DARK_TEXT = (40, 40, 40)
BLUE_BTN = (37, 99, 235)
TEAL_BTN = (20, 130, 110)
RED_TEXT = (190, 30, 30)


def font(size=16):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except Exception:
        return ImageFont.load_default()


def base_canvas(w=1000, h=650):
    img = Image.new("RGB", (w, h), WHITE)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 56], fill=NAVY)
    d.text((24, 16), "UNIVERSITY PORTAL", font=font(20), fill=WHITE)
    d.text((w - 180, 18), "Home  Help  Log in", font=font(14), fill=WHITE)
    return img, d


def example_1_registration():
    img, d = base_canvas()
    d.rounded_rectangle([160, 110, 840, 540], radius=10, outline=GRAY_BORDER, width=2)
    d.text((190, 140), "Student registration", font=font(22), fill=DARK_TEXT)
    d.text((190, 172), "Complete the form below to continue.", font=font(13), fill=(90, 90, 90))

    fields = [
        (190, 220, "Name", "Enter here"),
        (520, 220, "Date", "DD/MM/YYYY"),
        (190, 300, "Email", "Enter here"),
        (520, 300, "Program", "Choose"),
    ]
    for x, y, label, placeholder in fields:
        d.text((x, y), label, font=font(13), fill=DARK_TEXT)
        d.rounded_rectangle([x, y + 22, x + 290, y + 58], radius=6, outline=GRAY_BORDER, width=2)
        d.text((x + 10, y + 32), placeholder, font=font(13), fill=PALE_TEXT)

    # Inconsistent buttons: different shape/colour, misaligned
    d.rounded_rectangle([190, 400, 320, 440], radius=4, fill=BLUE_BTN)
    d.text((220, 410), "SUBMIT", font=font(14), fill=WHITE)
    d.rounded_rectangle([345, 405, 460, 445], radius=22, fill=TEAL_BTN)
    d.text((375, 418), "Cancel", font=font(14), fill=WHITE)

    d.text((190, 470), "* Required fields are not clearly indicated", font=font(12), fill=RED_TEXT)
    d.text((190, 495), "No visible progress, help, or confirmation information", font=font(12), fill=RED_TEXT)

    img.save(os.path.join(OUT_DIR, "example_1_registration.png"))
    return {
        "file": "example_1_registration.png",
        "issues": [
            {"category": "accessibility-forms", "region": [190, 470, 600, 490], "note": "Required fields not marked"},
            {"category": "layout-hierarchy", "region": [190, 400, 460, 445], "note": "Submit/Cancel inconsistent style"},
            {"category": "heuristic-visibility", "region": [190, 495, 700, 515], "note": "No visible feedback/progress"},
            {"category": "accessibility-contrast", "region": [200, 242, 480, 278], "note": "Pale placeholder text"},
        ],
    }


def example_2_login():
    img, d = base_canvas()
    d.rounded_rectangle([300, 140, 700, 480], radius=10, outline=GRAY_BORDER, width=2)
    d.text((330, 170), "Sign in", font=font(22), fill=DARK_TEXT)

    d.text((330, 220), "Username", font=font(13), fill=DARK_TEXT)
    d.rounded_rectangle([330, 242, 670, 278], radius=6, outline=GRAY_BORDER, width=2)

    d.text((330, 300), "Password", font=font(13), fill=DARK_TEXT)
    d.rounded_rectangle([330, 322, 670, 358], radius=6, outline=GRAY_BORDER, width=2)

    # tiny "forgot password" link / icon-only control -> undersized target
    d.ellipse([640, 322, 660, 342], outline=(120, 120, 120), width=1)

    d.rounded_rectangle([330, 390, 480, 428], radius=6, fill=BLUE_BTN)
    d.text((375, 400), "LOG IN", font=font(14), fill=WHITE)

    img.save(os.path.join(OUT_DIR, "example_2_login.png"))
    return {
        "file": "example_2_login.png",
        "issues": [
            {"category": "accessibility-target-size", "region": [640, 322, 660, 342], "note": "Icon-sized control below 24px"},
        ],
    }


def example_3_dashboard_overload():
    img, d = base_canvas()
    d.text((40, 80), "Admin dashboard", font=font(22), fill=DARK_TEXT)
    labels = ["Save", "Export", "Delete", "Archive", "Duplicate", "Share", "Print", "Settings"]
    x, y = 40, 130
    for i, lab in enumerate(labels):
        bx = x + (i % 4) * 230
        by = y + (i // 4) * 60
        d.rounded_rectangle([bx, by, bx + 200, by + 40], radius=6, fill=(90, 90, 200))
        d.text((bx + 70, by + 10), lab, font=font(13), fill=WHITE)
    d.text((40, 280), "Too many equally weighted actions with no clear primary action.", font=font(13), fill=RED_TEXT)
    img.save(os.path.join(OUT_DIR, "example_3_dashboard_overload.png"))
    return {
        "file": "example_3_dashboard_overload.png",
        "issues": [
            {"category": "heuristic-minimalism", "region": [40, 130, 940, 250], "note": "8 equally weighted buttons"},
        ],
    }


def example_4_checkout():
    img, d = base_canvas()
    d.rounded_rectangle([160, 110, 840, 540], radius=10, outline=GRAY_BORDER, width=2)
    d.text((190, 140), "Checkout", font=font(22), fill=DARK_TEXT)

    rows = [("Card number", 200), ("Expiry", 270), ("CVV", 270)]
    d.text((190, 200), "Card number", font=font(13), fill=DARK_TEXT)
    d.rounded_rectangle([190, 222, 500, 258], radius=6, outline=GRAY_BORDER, width=2)
    d.text((540, 200), "Expiry", font=font(13), fill=DARK_TEXT)
    d.rounded_rectangle([540, 222, 650, 258], radius=6, outline=GRAY_BORDER, width=2)
    # misaligned CVV field (not matching column grid of the row above)
    d.text((700, 205), "CVV", font=font(13), fill=DARK_TEXT)
    d.rounded_rectangle([690, 227, 780, 258], radius=6, outline=GRAY_BORDER, width=2)

    d.rounded_rectangle([190, 320, 340, 362], radius=6, fill=(25, 140, 60))
    d.text((220, 332), "PAY NOW", font=font(14), fill=WHITE)
    d.rounded_rectangle([360, 324, 470, 358], radius=18, fill=(150, 150, 150))
    d.text((390, 334), "Back", font=font(13), fill=WHITE)

    img.save(os.path.join(OUT_DIR, "example_4_checkout.png"))
    return {
        "file": "example_4_checkout.png",
        "issues": [
            {"category": "layout-alignment", "region": [690, 200, 790, 258], "note": "CVV field misaligned vs row grid"},
            {"category": "layout-hierarchy", "region": [190, 320, 470, 362], "note": "Pay/Back inconsistent style"},
        ],
    }


def example_5_settings_spacing():
    img, d = base_canvas()
    d.text((40, 80), "Account settings", font=font(22), fill=DARK_TEXT)
    items = ["Profile", "Notifications", "Privacy", "Billing", "Security"]
    y = 130
    gaps = [40, 90, 45, 130, 42]  # intentionally inconsistent
    for i, item in enumerate(items):
        d.rounded_rectangle([40, y, 500, y + 36], radius=6, outline=GRAY_BORDER, width=1)
        d.text((56, y + 8), item, font=font(14), fill=DARK_TEXT)
        y += 36 + gaps[i]
    img.save(os.path.join(OUT_DIR, "example_5_settings_spacing.png"))
    return {
        "file": "example_5_settings_spacing.png",
        "issues": [
            {"category": "layout-spacing", "region": [40, 130, 500, 500], "note": "Inconsistent vertical gaps between rows"},
        ],
    }


def main():
    generators = [
        example_1_registration,
        example_2_login,
        example_3_dashboard_overload,
        example_4_checkout,
        example_5_settings_spacing,
    ]
    ground_truth = {"examples": [g() for g in generators]}

    import json
    with open(os.path.join(OUT_DIR, "ground_truth.json"), "w", encoding="utf-8") as f:
        json.dump(ground_truth, f, indent=2)
    print(f"Generated {len(generators)} example screenshots + ground_truth.json in {OUT_DIR}")


if __name__ == "__main__":
    main()
