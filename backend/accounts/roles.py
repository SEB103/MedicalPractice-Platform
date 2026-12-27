"""Practice staff roles, implemented as Django/Wagtail groups (see ADR 0001)."""

PRAXISLEITUNG = "Praxisleitung"
EMPFANG = "Empfang"

COMMON_PERMISSIONS = [
    ("wagtailadmin", "access_admin"),
    ("patients", "view_patient"),
    ("patients", "add_patient"),
    ("patients", "change_patient"),
    ("patients", "approve_patient"),
    ("appointments", "view_appointment"),
    ("appointments", "add_appointment"),
    ("appointments", "change_appointment"),
    ("contact", "view_contactmessage"),
    ("contact", "handle_contactmessage"),
    ("notifications", "handle_calltask"),
]

PRACTICE_SETTINGS_PERMISSIONS = [
    (app, f"{action}_{model}")
    for app, model in [
        ("practice", "service"),
        ("practice", "weeklywindow"),
        ("practice", "closure"),
        ("practice", "specialhours"),
        ("practice", "recurringblock"),
    ]
    for action in ("view", "add", "change", "delete")
] + [("practice", "change_schedulesettings")]

WEBSITE_PERMISSIONS = [
    ("cms", "change_sitecontent"),
    ("cms", "change_practicecontact"),
    ("cms", "change_appearance"),
    ("cms", "change_firstvisit"),
] + [
    ("cms", f"{action}_{model}") for model in ("faqitem", "legalpage") for action in ("view", "add", "change", "delete")
]

ROLE_PERMISSIONS = {
    EMPFANG: COMMON_PERMISSIONS,
    PRAXISLEITUNG: COMMON_PERMISSIONS
    + [
        ("patients", "block_patient"),
        ("patients", "export_patient"),
        ("patients", "erase_patient"),
        ("appointments", "view_statistics"),
        ("contact", "delete_contactmessage"),
        ("contact", "change_contactsettings"),
        ("notifications", "change_messagesettings"),
        ("accounts", "view_user"),
        ("accounts", "add_user"),
        ("accounts", "change_user"),
        ("texts", "view_text"),
        ("texts", "change_text"),
    ]
    + PRACTICE_SETTINGS_PERMISSIONS
    + WEBSITE_PERMISSIONS,
}
