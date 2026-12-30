"""Sample dataset: paired lost/found reports plus distractors.

Dates are relative to a base date so the demo and evaluation always look
fresh. The first six lost reports each have a true found counterpart;
``sample_pairs`` records that ground truth for offline evaluation.
"""
from __future__ import annotations

from datetime import date, timedelta

from .claims import set_secret
from .models import Report


def sample_reports(base: date | None = None) -> list[Report]:
    base = base or date.today()

    def d(days_ago: int) -> date:
        return base - timedelta(days=days_ago)

    lost = [
        Report(id="L001", kind="lost", title="Black leather wallet",
               description="Mera kala batwa gum ho gaya, andar CNIC aur bank card hai",
               category="wallet", colour="black", brand="",
               location="cafeteria", reported_on=d(3),
               contact_name="Ahmed Raza", contact_phone="03001234567"),
        Report(id="L002", kind="lost", title="Samsung mobile phone",
               description="Blue Samsung phone with cracked screen protector, hostel ke paas gira",
               category="mobile_phone", colour="blue", brand="Samsung",
               location="hostel", reported_on=d(2),
               contact_name="Fatima Noor", contact_phone="03219876543"),
        Report(id="L003", kind="lost", title="Bunch of keys with red keychain",
               description="Ghar ki chabiyan, lal keychain ke saath",
               category="keys", colour="red", brand="",
               location="parking", reported_on=d(5),
               contact_name="Bilal Hussain", contact_phone="03335551234"),
        Report(id="L004", kind="lost", title="Grey laptop bag",
               description="Gray backpack with laptop, charger and notes inside",
               category="bag", colour="gray", brand="Dell",
               location="library", reported_on=d(1),
               contact_name="Ayesha Khan", contact_phone="03450001122"),
        Report(id="L005", kind="lost", title="Black umbrella",
               description="Kali chhatri lecture hall mein reh gayi",
               category="umbrella", colour="black", brand="",
               location="lecture_hall", reported_on=d(4),
               contact_name="Usman Ali", contact_phone="03009998877"),
        Report(id="L006", kind="lost", title="White wireless earbuds",
               description="Safed earbuds case, charging case par sticker laga hai",
               category="headphones", colour="white", brand="Xiaomi",
               location="waiting_area", reported_on=d(2),
               contact_name="Hira Shahid", contact_phone="03124445566"),
        Report(id="L007", kind="lost", title="Brown leather watch",
               description="Bhoori strap wali ghari, canteen mein bhool gaya",
               category="watch", colour="brown", brand="Fossil",
               location="canteen", reported_on=d(6),
               contact_name="Hamza Tariq", contact_phone="03007776655"),
    ]
    found = [
        Report(id="F001", kind="found", title="Black wallet found",
               description="Kala batwa cafeteria ki table par mila, andar card hain",
               category="wallet", colour="kala", brand="",
               location="cafeteria", reported_on=d(3),
               contact_name="Desk Staff", contact_phone="03001110000"),
        Report(id="F002", kind="found", title="Blue Samsung phone",
               description="Neela Samsung mobile hostel gate ke paas mila, screen protector cracked",
               category="mobile_phone", colour="neela", brand="Samsung",
               location="hostel", reported_on=d(2),
               contact_name="Guard Room", contact_phone="03002220000"),
        Report(id="F003", kind="found", title="Keys with red keychain",
               description="Chabiyan parking mein mili, lal keychain laga hai",
               category="keys", colour="lal", brand="",
               location="parking", reported_on=d(4),
               contact_name="Desk Staff", contact_phone="03001110000"),
        Report(id="F004", kind="found", title="Grey Dell backpack",
               description="Gray bag library mein mila, andar laptop aur charger hai",
               category="bag", colour="grey", brand="Dell",
               location="library", reported_on=d(1),
               contact_name="Librarian", contact_phone="03003330000"),
        Report(id="F005", kind="found", title="Black umbrella",
               description="Kali chhatri lecture hall ki last bench par mili",
               category="umbrella", colour="kala", brand="",
               location="lecture_hall", reported_on=d(4),
               contact_name="Desk Staff", contact_phone="03001110000"),
        Report(id="F006", kind="found", title="White earbuds case",
               description="Safed earbuds charging case waiting area mein mila, sticker laga hai",
               category="headphones", colour="safed", brand="Xiaomi",
               location="waiting_area", reported_on=d(1),
               contact_name="Terminal Staff", contact_phone="03004440000"),
        # Distractors: real reports, but not the match for any lost item above.
        Report(id="F007", kind="found", title="Pink water bottle",
               description="Gulabi bottle cafeteria mein mili",
               category="other", colour="pink", brand="",
               location="cafeteria", reported_on=d(1),
               contact_name="Desk Staff", contact_phone="03001110000"),
        Report(id="F008", kind="found", title="Black notebook",
               description="Kali notebook library table par mili, physics notes",
               category="books", colour="black", brand="",
               location="library", reported_on=d(2),
               contact_name="Librarian", contact_phone="03003330000"),
    ]
    set_secret(found[0], "Wallet ke andar kis bank ka card hai?", "Meezan Bank")
    set_secret(found[1], "Phone ke wallpaper par kya hai?", "green mosque")
    set_secret(found[3], "Bag ke andar laptop ke ilawa kya hai?", "charger and notes")
    return lost + found


def sample_pairs() -> list[tuple[str, str]]:
    """Ground truth (lost_id, found_id) pairs in the sample dataset."""
    return [("L001", "F001"), ("L002", "F002"), ("L003", "F003"),
            ("L004", "F004"), ("L005", "F005"), ("L006", "F006")]
