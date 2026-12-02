from __future__ import annotations

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent


def get_font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_scam_poster() -> Path:
    img = Image.new("RGB", (1100, 820), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1100, 115], fill=(15, 23, 42))
    draw.text((48, 28), "URGENT INTERNSHIP CALLING - 2026 BATCH", fill=(255, 255, 255), font=get_font(34, True))
    draw.text(
        (48, 74),
        "Claimed Employer: Infosys Technologies | Remote / Bengaluru",
        fill=(148, 163, 184),
        font=get_font(20),
    )

    lines = [
        ("Role: Software Engineering Intern (Stipend: Rs. 35,000/month)", (15, 23, 42), True, 26),
        ("", None, False, 10),
        ("Congratulations! You are shortlisted for Direct Selection without interview.", (30, 41, 59), False, 23),
        ("Only 3 slots left! Guaranteed internship offer letter issued immediately.", (30, 41, 59), False, 23),
        ("", None, False, 10),
        ("MANDATORY ACTION REQUIRED WITHIN 6 HOURS:", (185, 28, 28), True, 24),
        ("1. Pay Rs. 2,500 registration fee today to secure your internship position", (15, 23, 42), False, 22),
        ("   or your offer will be cancelled immediately.", (15, 23, 42), False, 22),
        ("2. Send your Aadhaar card, PAN card, and bank account details to confirm.", (15, 23, 42), False, 22),
        ("3. Contact HR only on WhatsApp after payment.", (15, 23, 42), False, 22),
        ("", None, False, 14),
        ("Recruiter Email: infosys.hr.careers2026@gmail.com", (30, 64, 175), True, 22),
        ("Website: https://infosys-careers-portal.xyz", (30, 64, 175), True, 22),
        ("Application Link: https://forms.gle/demo-apply", (30, 64, 175), True, 22),
    ]

    y = 148
    for text, color, bold, sz in lines:
        if text:
            draw.text((48, y), text, fill=color, font=get_font(sz, bold))
        y += sz + 14

    out = OUT_DIR / "scam_internship_poster.png"
    img.save(out)
    return out


def make_legit_poster() -> Path:
    img = Image.new("RGB", (1100, 760), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1100, 115], fill=(17, 24, 39))
    draw.text((48, 28), "SUMMER INTERNSHIP CALL - ENGINEERING COHORT", fill=(255, 255, 255), font=get_font(32, True))
    draw.text(
        (48, 74),
        "Organization: Stripe | Location: Bengaluru / Hybrid",
        fill=(110, 231, 183),
        font=get_font(20),
    )

    lines = [
        ("Position: Backend Engineering Intern (Paid Monthly Stipend)", (15, 23, 42), True, 26),
        ("", None, False, 10),
        ("Hiring Process:", (15, 23, 42), True, 24),
        ("- Submit resume and GitHub portfolio via official careers portal.", (30, 41, 59), False, 22),
        ("- Complete online coding assessment followed by two technical interviews.", (30, 41, 59), False, 22),
        ("", None, False, 10),
        ("Candidate Safety Notice:", (6, 95, 70), True, 24),
        ("Applicants are not required to pay any registration fee at any stage.", (15, 23, 42), False, 22),
        ("Beware of scammers asking for money; we never charge fees for interviews.", (15, 23, 42), False, 22),
        ("", None, False, 14),
        ("Official Contact: university@stripe.com", (30, 64, 175), True, 22),
        ("Official Careers Portal: https://stripe.com/jobs", (30, 64, 175), True, 22),
    ]

    y = 148
    for text, color, bold, sz in lines:
        if text:
            draw.text((48, y), text, fill=color, font=get_font(sz, bold))
        y += sz + 14

    out = OUT_DIR / "legit_internship_notice.png"
    img.save(out)
    return out


if __name__ == "__main__":
    p1 = make_scam_poster()
    p2 = make_legit_poster()
    print(f"Generated:\n- {p1}\n- {p2}")
