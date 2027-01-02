"""Every word on the screens, in English and Polish.

Guests should understand a text at a glance: short, no technical words, and no forms that
guess whether one or more people, women or men stand in front of the booth.
"""

from __future__ import annotations

from datetime import date

LANGUAGES = (("en", "English"), ("pl", "Polski"))

_TEXTS: dict[str, tuple[str, str]] = {
    # Start
    "start": ("START", "START"),
    "start_hint": (
        "Choose a design, strike a pose, take your print",
        "Wybierz szablon, zapozuj i zabierz wydruk",
    ),
    "start_hint_short": ("Strike a pose, take your print", "Zapozuj i zabierz wydruk"),
    "no_camera": ("The camera is not connected", "Kamera nie jest podłączona"),
    "no_camera_hint": (
        "Please tell the host. The booth goes on by itself once the camera is back.",
        "Daj znać organizatorom. Fotobudka ruszy sama, gdy kamera wróci.",
    ),
    "no_design": ("There is no design to print", "Brakuje szablonu wydruku"),
    "no_design_hint": ("Please tell the host.", "Daj znać organizatorom."),
    "printing_pill": ("Printing, {seconds} s", "Drukuję, {seconds} s"),
    "storage_low": ("The memory card is almost full", "Karta pamięci jest prawie pełna"),
    "storage_low_fix": (
        "Copy the folder data/sessions to another computer and delete old photos.",
        "Skopiuj folder data/sessions na inny komputer i usuń stare zdjęcia.",
    ),
    # Designs
    "choose_design": ("Choose a design", "Wybierz szablon"),
    "photos": ("{n} photo|{n} photos", "{n} zdjęcie|{n} zdjęcia|{n} zdjęć"),
    "two_strips": ("2 strips", "2 paski"),
    "full_print": ("10 × 15 cm", "10 × 15 cm"),
    # Photos
    "find_place": ("Find your place", "Znajdź swoje miejsce"),
    "next_pose": ("Next pose!", "Kolejna poza!"),
    "look_up": ("Look at the camera!", "Patrz w kamerę!"),
    "photo_of": ("Photo {n} of {total}", "Zdjęcie {n} z {total}"),
    "praise": (
        "Great!|Lovely!|Beautiful!|Perfect!",
        "Super!|Pięknie!|Cudownie!|Idealnie!",
    ),
    "cancel": ("Cancel", "Przerwij"),
    "photo_failed": ("The photo did not work out", "Zdjęcie się nie udało"),
    "photo_failed_hint": ("Please try once more.", "Spróbuj jeszcze raz."),
    # Result
    "choose_look": ("Choose a look", "Wybierz filtr"),
    "look_original": ("Original", "Oryginał"),
    "look_glow": ("Glow", "Blask"),
    "look_vivid": ("Vivid", "Żywe"),
    "look_golden": ("Golden", "Złoty"),
    "look_vintage": ("Vintage", "Vintage"),
    "look_sepia": ("Sepia", "Sepia"),
    "look_mono": ("B & W", "Czerń i biel"),
    "look_pop": ("Pop", "Pop"),
    "how_many_strips": ("How many strips?", "Ile pasków?"),
    "how_many_prints": ("How many prints?", "Ile wydruków?"),
    "print": ("Print", "Drukuj"),
    "start_over": ("Start over", "Od nowa"),
    "start_over_sure": ("Take all photos again?", "Zrobić wszystkie zdjęcia od nowa?"),
    "finish": ("Finish", "Zakończ"),
    "no_print": ("Without a print", "Bez wydruku"),
    "tap_photo": ("Tap a photo to take it again", "Dotknij zdjęcia, żeby je powtórzyć"),
    "retake_sure": ("Take this photo again?", "Powtórzyć to zdjęcie?"),
    "nice_photos": ("There you are!", "Gotowe!"),
    "still_there": ("Still there?", "Jest tu ktoś?"),
    "still_there_hint": (
        "The booth starts from the beginning in {seconds} s.",
        "Za {seconds} s fotobudka zacznie od początku.",
    ),
    "go_on": ("Go on", "Dalej"),
    # Printing
    "printing": ("Printing your photos", "Drukuję zdjęcia"),
    "print_ready_in": ("Ready in about {seconds} s", "Gotowe za około {seconds} s"),
    "print_waits": (
        "{n} sheet before yours|{n} sheets before yours",
        "{n} kartka przed Twoją|{n} kartki przed Twoją|{n} kartek przed Twoją",
    ),
    "print_passes": (
        "The paper goes in and out four times. Take it when it lies still.",
        "Papier wjeżdża i wyjeżdża cztery razy. Zabierz go, gdy się zatrzyma.",
    ),
    "print_out": ("Take your print!", "Zabierz wydruk!"),
    "print_cut": ("Cut it in the middle for two strips.", "Przetnij go na pół, będą dwa paski."),
    "more_prints": ("One more", "Jeszcze jeden"),
    "more_strips": ("2 more strips", "Jeszcze 2 paski"),
    "thank_you": ("Thank you!", "Dziękujemy!"),
    "photos_saved": ("Your photos are saved.", "Zdjęcia są zapisane."),
    "scan_code": ("Scan for your photos", "Zeskanuj i pobierz zdjęcia"),
    # Printer
    "printer_paper": ("The printer is out of paper", "W drukarce skończył się papier"),
    "printer_paper_fix": (
        "Pull out the paper cassette, load up to 18 sheets with the glossy side up and push "
        "it back in. Leave the printer switched on.",
        "Wyjmij kasetę, włóż najwyżej 18 kartek błyszczącą stroną do góry i wsuń ją "
        "z powrotem. Nie wyłączaj drukarki.",
    ),
    "printer_ink": ("The printer is out of ink", "W drukarce skończył się tusz"),
    "printer_ink_fix": (
        "Open the small door on the side of the printer and change the ink cassette. Leave "
        "the printer switched on.",
        "Otwórz klapkę z boku drukarki i wymień kasetę z tuszem. Nie wyłączaj drukarki.",
    ),
    "printer_tray": ("The paper cassette is missing", "Brakuje kasety z papierem"),
    "printer_tray_fix": (
        "Push the cassette into the printer as far as it goes. Its outer cover stays open.",
        "Wsuń kasetę do drukarki do oporu. Jej zewnętrzna klapka zostaje otwarta.",
    ),
    "printer_jam": ("The paper is stuck", "Papier się zaciął"),
    "printer_jam_fix": (
        "Pull the paper out gently. If it holds on, switch the printer off and on again until "
        "the paper comes out.",
        "Delikatnie wyciągnij papier. Jeśli nie puszcza, wyłącz i włącz drukarkę, aż papier "
        "wyjdzie.",
    ),
    "printer_mismatch": ("Paper and ink do not match", "Papier i tusz nie pasują do siebie"),
    "printer_mismatch_fix": (
        "The booth needs paper and ink in postcard size.",
        "Fotobudka potrzebuje papieru i tuszu w rozmiarze pocztówki.",
    ),
    "printer_off": ("The printer is switched off", "Drukarka jest wyłączona"),
    "printer_off_fix": (
        "Switch it on and check its USB cable.",
        "Włącz ją i sprawdź kabel USB.",
    ),
    "printer_missing": ("No printer is set up", "Drukarka nie jest ustawiona"),
    "printer_missing_fix": (
        "Add it to CUPS and enter the name of its queue, see docs/printer-setup.md.",
        "Dodaj ją w CUPS i wpisz nazwę kolejki, opis jest w docs/printer-setup.md.",
    ),
    "printer_other": ("The printer needs help", "Drukarka potrzebuje pomocy"),
    "printer_other_fix": (
        "See what its own display says.",
        "Sprawdź, co pokazuje jej własny ekran.",
    ),
    "printer_keeps": (
        "No print is lost. They come out by themselves once the printer works again.",
        "Żaden wydruk nie przepadnie. Wyjdą same, gdy drukarka znów ruszy.",
    ),
    "tell_host": ("Please tell the host.", "Daj znać organizatorom."),
    "try_again": ("Try again", "Spróbuj ponownie"),
    "close": ("Close", "Zamknij"),
    # PIN
    "enter_pin": ("Enter the PIN", "Podaj PIN"),
    "wrong_pin": ("Wrong PIN, try again", "Zły PIN, spróbuj ponownie"),
    # Settings
    "settings": ("Settings", "Ustawienia"),
    "pin": ("PIN for these settings", "PIN do tych ustawień"),
    "pin_hint": ("Digits only, empty for none", "Same cyfry, puste pole wyłącza"),
    "pin_known": (
        "Everybody can read this PIN on GitHub, choose your own",
        "Ten PIN każdy może przeczytać na GitHubie, ustaw własny",
    ),
    "pin_none": ("None", "Brak"),
    "pin_digits": ("A PIN has digits only", "PIN może mieć tylko cyfry"),
    "tab_event": ("Event", "Impreza"),
    "tab_designs": ("Designs", "Szablony"),
    "tab_photos": ("Photos", "Zdjęcia"),
    "tab_printer": ("Printer", "Drukarka"),
    "tab_network": ("Network", "Sieć"),
    "tab_system": ("System", "System"),
    "event_name": ("Name of the event", "Nazwa imprezy"),
    "event_name_hint": (
        "On the start screen and on the prints",
        "Na ekranie startowym i na wydrukach",
    ),
    "event_date": ("Date on the prints", "Data na wydrukach"),
    "event_date_hint": ("Empty prints the date of the day", "Puste pole drukuje datę dnia"),
    "language": ("Language", "Język"),
    "language_hint": (
        "Of the screens and of the words on the prints",
        "Ekranów i napisów na wydrukach",
    ),
    "guests_choose": ("Guests choose the design", "Goście wybierają szablon"),
    "guests_choose_on": (
        "Tap the designs they may choose from",
        "Dotknij szablonów, z których mogą wybierać",
    ),
    "guests_choose_off": ("Tap the design for everybody", "Dotknij szablonu dla wszystkich"),
    "reload_designs": ("Look for new designs", "Poszukaj nowych szablonów"),
    "first_countdown": ("Before the first photo", "Przed pierwszym zdjęciem"),
    "next_countdown": ("Before the next photos", "Przed kolejnymi zdjęciami"),
    "seconds": ("{n} s", "{n} s"),
    "filters": ("Filters for the photos", "Filtry do zdjęć"),
    "mirror": ("Mirror image", "Odbicie lustrzane"),
    "mirror_hint": (
        "Guests see themselves as in a mirror",
        "Goście widzą się jak w lustrze",
    ),
    "lamp": ("Lamp", "Lampa"),
    "lamp_power": ("Brightness of the lamp", "Jasność lampy"),
    "lamp_test": ("Switch on for 2 s", "Włącz na 2 s"),
    "lamp_none": ("Switched off in the config, or not found", "Wyłączona w pliku lub nie działa"),
    "lamp_sent": ("The lamp should be on now", "Lampa powinna teraz świecić"),
    "lamp_failed": ("The lamp does not answer", "Lampa nie odpowiada"),
    "printing_on": ("Printing", "Drukowanie"),
    "printing_on_hint": (
        "Switched off, the booth only takes photos",
        "Po wyłączeniu fotobudka tylko robi zdjęcia",
    ),
    "printer_ready": ("The printer is ready", "Drukarka jest gotowa"),
    "printer_busy": (
        "{n} sheet to print|{n} sheets to print",
        "{n} kartka do wydruku|{n} kartki do wydruku|{n} kartek do wydruku",
    ),
    "sheets_printed": ("Printed sheets", "Wydrukowane kartki"),
    "reset": ("Reset", "Wyzeruj"),
    "max_copies": ("Most sheets per session", "Najwięcej kartek na sesję"),
    "test_print": ("Print a test page", "Wydrukuj stronę testową"),
    "test_sent": ("The test page is on its way", "Strona testowa idzie do druku"),
    "test_read": (
        "Read the number at each edge of the paper.",
        "Odczytaj liczbę przy każdej krawędzi papieru.",
    ),
    "test_right": (
        "Move right: (left − right) : 2",
        "Przesuń w prawo: (lewa − prawa) : 2",
    ),
    "test_down": ("Move down: (top − bottom) : 2", "Przesuń w dół: (górna − dolna) : 2"),
    "test_now": (
        "Now: right {right} mm, down {down} mm",
        "Teraz: w prawo {right} mm, w dół {down} mm",
    ),
    "clear_queue": ("Cancel all prints", "Anuluj wydruki"),
    "shift_x": ("Move the print right", "Przesuń wydruk w prawo"),
    "shift_y": ("Move the print down", "Przesuń wydruk w dół"),
    "shift_hint": (
        "The rulers on the test page show what was cut off",
        "Linijki na stronie testowej pokazują, ile ucięło",
    ),
    "last_prints": ("Print again", "Wydrukuj jeszcze raz"),
    "last_prints_sure": ("Print this sheet again?", "Wydrukować tę kartkę jeszcze raz?"),
    "last_prints_none": ("Nothing has been printed yet", "Nie ma jeszcze wydruków"),
    "upload": ("Upload to the cloud", "Wysyłanie do chmury"),
    "upload_off": ("Not set up", "Nieustawione"),
    "upload_waiting": (
        "{n} file waits to be sent|{n} files wait to be sent",
        "{n} plik czeka na wysłanie|{n} pliki czekają na wysłanie|{n} plików czeka na wysłanie",
    ),
    "upload_all_sent": ("Everything has been sent", "Wszystko wysłane"),
    "upload_test": ("Test", "Sprawdź"),
    "upload_works": ("The test file has arrived", "Plik próbny dotarł"),
    "upload_fails": (
        "No success. Check the network, share_url and the password",
        "Nie udało się. Sprawdź sieć, share_url i hasło",
    ),
    "testing": ("One moment…", "Chwila…"),
    "address": ("Address of the booth", "Adres fotobudki"),
    "no_address": ("Not connected", "Brak połączenia"),
    "wifi": ("Wi-Fi", "Wi-Fi"),
    "wifi_missing": ("No Wi-Fi control on this system", "Ten system nie steruje Wi-Fi"),
    "wifi_connected": ("Connected to {name}", "Połączono z {name}"),
    "wifi_scan": ("Look for networks", "Poszukaj sieci"),
    "wifi_scanning": ("Looking for networks…", "Szukam sieci…"),
    "wifi_found_none": ("No networks found", "Nie znaleziono sieci"),
    "wifi_password": ("Password for {name}", "Hasło do {name}"),
    "wifi_connecting": ("Connecting to {name}…", "Łączę z {name}…"),
    "wifi_failed": ("No success: {error}", "Nie udało się: {error}"),
    "storage": ("Free space", "Wolne miejsce"),
    "storage_value": ("{free} of {total} GB", "{free} z {total} GB"),
    "temperature": ("Temperature", "Temperatura"),
    "power_supply": ("Power supply", "Zasilanie"),
    "power_fine": ("Fine", "W porządku"),
    "power_low": ("Too weak, use the 27 W supply", "Za słabe, potrzebny zasilacz 27 W"),
    "power_was_low": ("Was too weak for a moment", "Chwilami było za słabe"),
    "too_hot": ("Too hot, the Pi slows down", "Za gorąco, Pi zwalnia"),
    "unknown": ("Unknown", "Nieznane"),
    "fullscreen": ("Full screen", "Pełny ekran"),
    "exit_app": ("Close the booth", "Zamknij program"),
    "restart": ("Restart", "Uruchom ponownie"),
    "shut_down": ("Shut down", "Wyłącz"),
    "exit_sure": ("Close the booth program?", "Zamknąć program fotobudki?"),
    "restart_sure": ("Restart the Raspberry Pi?", "Uruchomić Raspberry Pi ponownie?"),
    "shut_down_sure": ("Switch the Raspberry Pi off?", "Wyłączyć Raspberry Pi?"),
    "clear_sure": ("Cancel all waiting prints?", "Anulować wszystkie czekające wydruki?"),
    "yes": ("Yes", "Tak"),
    "no": ("No", "Nie"),
    "did_not_work": ("That did not work", "To się nie udało"),
    "not_saved": (
        "The settings could not be saved",
        "Nie udało się zapisać ustawień",
    ),
    "key_space": ("space", "spacja"),
    "key_done": ("Done", "Gotowe"),
}

_MONTHS = {
    "en": "January February March April May June July August September October November December",
    "pl": "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października "
    "listopada grudnia",
}

_language = "en"


def set_language(language: str) -> None:
    global _language
    _language = language if language in dict(LANGUAGES) else "en"


def language() -> str:
    return _language


def tr(key: str, **values: object) -> str:
    """The text ``key``. With ``n`` it also picks the plural."""
    text = _TEXTS[key][1 if _language == "pl" else 0]
    if "|" in text and "n" in values:
        forms = text.split("|")
        text = forms[min(_plural(int(values["n"])), len(forms) - 1)]  # type: ignore[call-overload]
    return text.format(**values) if values else text


def choices(key: str) -> list[str]:
    """All variants of a text that has several."""
    return _TEXTS[key][1 if _language == "pl" else 0].split("|")


def _plural(n: int) -> int:
    if n == 1:
        return 0
    if _language == "pl" and not (2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14):
        return 2
    return 1


def format_number(value: float, form: str = ".1f") -> str:
    """With the decimal sign of the language: 0.5 or 0,5."""
    text = format(value, form)
    return text.replace(".", ",") if _language == "pl" else text


def format_date(day: date) -> str:
    return f"{day.day} {_MONTHS[_language].split()[day.month - 1]} {day.year}"
