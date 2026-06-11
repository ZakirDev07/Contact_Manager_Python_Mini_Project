"""
╔══════════════════════════════════════════════════════════════╗
║              CONTACT MANAGER - Python Mini Project           ║
║       Topics: Functions, Error Handling, Exception Handling  ║
╚══════════════════════════════════════════════════════════════╝
"""

import re
import os
import json

# ─────────────────────────────────────────────
# 📁 FILE PATH (contacts saved here)
# ─────────────────────────────────────────────
CONTACTS_FILE = "contacts.json"


# ══════════════════════════════════════════════
# 🔧 CUSTOM EXCEPTIONS
# ══════════════════════════════════════════════

class ContactAlreadyExistsError(Exception):
    """Raised when a contact with the same phone number already exists."""
    pass


class ContactNotFoundError(Exception):
    """Raised when a contact cannot be found."""
    pass


class InvalidPhoneNumberError(Exception):
    """Raised when a phone number format is invalid."""
    pass


class InvalidEmailError(Exception):
    """Raised when an email format is invalid."""
    pass


class EmptyNameError(Exception):
    """Raised when a name field is left blank."""
    pass


# ══════════════════════════════════════════════
# 💾 FILE OPERATIONS (Load & Save)
# ══════════════════════════════════════════════

def load_contacts() -> dict:
    """Load contacts from JSON file. Returns empty dict if file not found."""
    try:
        with open(CONTACTS_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}   # First run – no file yet
    except json.JSONDecodeError:
        print("⚠️  Warning: contacts file is corrupted. Starting fresh.")
        return {}


def save_contacts(contacts: dict) -> None:
    """Save the contacts dictionary to a JSON file."""
    try:
        with open(CONTACTS_FILE, "w") as f:
            json.dump(contacts, f, indent=4)
    except IOError as e:
        print(f"❌ Error saving contacts: {e}")


# ══════════════════════════════════════════════
# ✅ VALIDATORS
# ══════════════════════════════════════════════

def validate_phone(phone: str) -> str:
    """
    Validates and normalises a phone number.
    Accepts: 10-digit numbers, optionally prefixed with +91 or 0.
    Returns the cleaned 10-digit string.
    Raises InvalidPhoneNumberError on bad input.
    """
    cleaned = re.sub(r"[\s\-\(\)]", "", phone)   # strip spaces/dashes/parens
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    elif cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    elif cleaned.startswith("0") and len(cleaned) == 11:
        cleaned = cleaned[1:]

    if not re.fullmatch(r"[6-9]\d{9}", cleaned):
        raise InvalidPhoneNumberError(
            f"'{phone}' is not a valid Indian mobile number. "
            "Must be 10 digits starting with 6-9."
        )
    return cleaned


def validate_email(email: str) -> str:
    """
    Validates email format.
    Returns the email in lowercase.
    Raises InvalidEmailError on bad input.
    """
    email = email.strip().lower()
    if not re.fullmatch(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}", email):
        raise InvalidEmailError(f"'{email}' is not a valid email address.")
    return email


def validate_name(name: str) -> str:
    """
    Ensures name is non-empty and only contains letters/spaces/dots/hyphens.
    Returns title-cased name.
    Raises EmptyNameError or ValueError.
    """
    name = name.strip()
    if not name:
        raise EmptyNameError("Name cannot be empty.")
    if not re.fullmatch(r"[A-Za-z][A-Za-z\s.\-']{0,49}", name):
        raise ValueError(
            "Name must start with a letter and contain only letters, "
            "spaces, dots, hyphens, or apostrophes (max 50 chars)."
        )
    return name.title()


# ══════════════════════════════════════════════
# ➕ ADD CONTACT
# ══════════════════════════════════════════════

def add_contact(contacts: dict) -> None:
    """
    Prompts user for contact details and adds to the contacts dictionary.
    Handles duplicate phone numbers, duplicate names, and invalid inputs.
    """
    print("\n─── Add New Contact ───────────────────────────")

    # ── Name ──
    try:
        name = validate_name(input("  Full Name   : "))
    except (EmptyNameError, ValueError) as e:
        print(f"  ❌ {e}")
        return

    # ── Phone ──
    try:
        phone = validate_phone(input("  Phone       : "))
    except InvalidPhoneNumberError as e:
        print(f"  ❌ {e}")
        return

    # ── Check duplicate phone ──
    if phone in contacts:
        existing = contacts[phone]
        raise ContactAlreadyExistsError(
            f"Phone {phone} is already saved under '{existing['name']}'."
        )

    # ── Check duplicate name (warn, don't block) ──
    duplicates = [c for c in contacts.values() if c["name"].lower() == name.lower()]
    if duplicates:
        print(f"  ⚠️  Warning: A contact named '{name}' already exists "
              f"(phone: {duplicates[0]['phone']}).")
        confirm = input("  Still add this contact? (y/n): ").strip().lower()
        if confirm != "y":
            print("  ↩️  Contact not added.")
            return

    # ── Email (optional) ──
    email_input = input("  Email (optional, press Enter to skip): ").strip()
    email = ""
    if email_input:
        try:
            email = validate_email(email_input)
        except InvalidEmailError as e:
            print(f"  ❌ {e}")
            return

    # ── Address (optional) ──
    address = input("  Address (optional): ").strip()

    # ── Group / Label ──
    print("  Groups: 1) Family  2) Friend  3) Work  4) Other")
    group_choice = input("  Choose group (1-4, default=4): ").strip()
    group_map = {"1": "Family", "2": "Friend", "3": "Work", "4": "Other"}
    group = group_map.get(group_choice, "Other")

    # ── Save ──
    contacts[phone] = {
        "name":    name,
        "phone":   phone,
        "email":   email,
        "address": address,
        "group":   group,
        "favourite": False
    }
    save_contacts(contacts)
    print(f"\n  ✅ Contact '{name}' ({phone}) added successfully under [{group}]!")


# ══════════════════════════════════════════════
# 🗑️  DELETE CONTACT
# ══════════════════════════════════════════════

def delete_contact(contacts: dict) -> None:
    """
    Deletes a contact by name or phone number.
    Handles multiple matches (same name) with a selection prompt.
    """
    print("\n─── Delete Contact ─────────────────────────────")
    query = input("  Enter name or phone to delete: ").strip()

    if not query:
        print("  ❌ Please enter a name or phone number.")
        return

    matches = _find_matches(contacts, query)

    if not matches:
        raise ContactNotFoundError(f"No contact found matching '{query}'.")

    if len(matches) == 1:
        phone, info = matches[0]
    else:
        print(f"\n  Found {len(matches)} contacts:")
        for i, (ph, inf) in enumerate(matches, 1):
            print(f"  {i}. {inf['name']} | {ph}")
        try:
            choice = int(input("  Select number to delete: ")) - 1
            if not (0 <= choice < len(matches)):
                raise IndexError
            phone, info = matches[choice]
        except (ValueError, IndexError):
            print("  ❌ Invalid selection.")
            return

    confirm = input(f"  Delete '{info['name']}' ({phone})? (y/n): ").strip().lower()
    if confirm == "y":
        del contacts[phone]
        save_contacts(contacts)
        print(f"  ✅ Contact '{info['name']}' deleted.")
    else:
        print("  ↩️  Deletion cancelled.")


# ══════════════════════════════════════════════
# 🔍 SEARCH CONTACT
# ══════════════════════════════════════════════

def search_contact(contacts: dict) -> None:
    """
    Searches contacts by name (partial match) OR phone number.
    Automatically detects if the query is a number and filters accordingly.
    """
    print("\n─── Search Contact ─────────────────────────────")
    query = input("  Enter name or phone to search: ").strip()

    if not query:
        print("  ❌ Search query cannot be empty.")
        return

    matches = _find_matches(contacts, query)

    if not matches:
        print(f"  🔍 No contacts found matching '{query}'.")
    else:
        print(f"\n  Found {len(matches)} result(s) for '{query}':\n")
        for _, info in matches:
            _print_contact(info)


# ══════════════════════════════════════════════
# ✏️  UPDATE CONTACT
# ══════════════════════════════════════════════

def update_contact(contacts: dict) -> None:
    """
    Updates a contact's details (name, email, address, group, favourite).
    Phone number (key) cannot be changed – user must delete and re-add.
    """
    print("\n─── Update Contact ─────────────────────────────")
    query = input("  Enter name or phone to update: ").strip()

    if not query:
        print("  ❌ Please enter a name or phone number.")
        return

    matches = _find_matches(contacts, query)
    if not matches:
        raise ContactNotFoundError(f"No contact found matching '{query}'.")

    if len(matches) > 1:
        print(f"\n  Found {len(matches)} contacts:")
        for i, (ph, inf) in enumerate(matches, 1):
            print(f"  {i}. {inf['name']} | {ph}")
        try:
            choice = int(input("  Select number to update: ")) - 1
            if not (0 <= choice < len(matches)):
                raise IndexError
        except (ValueError, IndexError):
            print("  ❌ Invalid selection.")
            return
        phone, info = matches[choice]
    else:
        phone, info = matches[0]

    print(f"\n  Editing: {info['name']} | {phone}")
    print("  (Press Enter to keep current value)\n")

    # ── Name ──
    new_name = input(f"  Name [{info['name']}]: ").strip()
    if new_name:
        try:
            info["name"] = validate_name(new_name)
        except (EmptyNameError, ValueError) as e:
            print(f"  ❌ {e}"); return

    # ── Email ──
    new_email = input(f"  Email [{info['email'] or 'none'}]: ").strip()
    if new_email:
        try:
            info["email"] = validate_email(new_email)
        except InvalidEmailError as e:
            print(f"  ❌ {e}"); return

    # ── Address ──
    new_address = input(f"  Address [{info['address'] or 'none'}]: ").strip()
    if new_address:
        info["address"] = new_address

    # ── Group ──
    print("  Groups: 1) Family  2) Friend  3) Work  4) Other")
    new_group = input(f"  Group [{info['group']}] (1-4): ").strip()
    group_map = {"1": "Family", "2": "Friend", "3": "Work", "4": "Other"}
    if new_group in group_map:
        info["group"] = group_map[new_group]

    # ── Favourite ──
    fav = input(f"  Favourite [{info['favourite']}]? (y/n): ").strip().lower()
    if fav == "y":
        info["favourite"] = True
    elif fav == "n":
        info["favourite"] = False

    contacts[phone] = info
    save_contacts(contacts)
    print(f"\n  ✅ Contact '{info['name']}' updated successfully!")


# ══════════════════════════════════════════════
# 📋 VIEW ALL CONTACTS
# ══════════════════════════════════════════════

def view_all_contacts(contacts: dict) -> None:
    """Displays all contacts, optionally filtered by group."""
    if not contacts:
        print("\n  📭 No contacts saved yet.")
        return

    print("\n─── All Contacts ───────────────────────────────")
    print("  Filter: 1) All  2) Family  3) Friend  4) Work  5) Favourites")
    choice = input("  Choose (default=1): ").strip()

    filter_map = {
        "2": "Family", "3": "Friend", "4": "Work"
    }

    if choice in filter_map:
        group = filter_map[choice]
        filtered = {k: v for k, v in contacts.items() if v["group"] == group}
        title = group
    elif choice == "5":
        filtered = {k: v for k, v in contacts.items() if v["favourite"]}
        title = "Favourites ⭐"
    else:
        filtered = contacts
        title = "All"

    if not filtered:
        print(f"\n  📭 No contacts in [{title}].")
        return

    # Sort alphabetically by name
    sorted_contacts = sorted(filtered.values(), key=lambda c: c["name"].lower())
    print(f"\n  [{title}] — {len(sorted_contacts)} contact(s)\n")
    for info in sorted_contacts:
        _print_contact(info)


# ══════════════════════════════════════════════
# ⭐ TOGGLE FAVOURITE
# ══════════════════════════════════════════════

def toggle_favourite(contacts: dict) -> None:
    """Marks or unmarks a contact as favourite."""
    print("\n─── Toggle Favourite ────────────────────────────")
    query = input("  Enter name or phone: ").strip()
    matches = _find_matches(contacts, query)

    if not matches:
        raise ContactNotFoundError(f"No contact found matching '{query}'.")

    phone, info = matches[0]
    info["favourite"] = not info["favourite"]
    contacts[phone] = info
    save_contacts(contacts)
    status = "⭐ marked as favourite" if info["favourite"] else "removed from favourites"
    print(f"  ✅ '{info['name']}' {status}.")


# ══════════════════════════════════════════════
# 📊 CONTACT STATISTICS
# ══════════════════════════════════════════════

def show_statistics(contacts: dict) -> None:
    """Displays a summary/statistics of all contacts."""
    print("\n─── Contact Statistics ─────────────────────────")
    total = len(contacts)
    if total == 0:
        print("  📭 No contacts saved.")
        return

    groups = {"Family": 0, "Friend": 0, "Work": 0, "Other": 0}
    favourites = 0
    with_email = 0

    for c in contacts.values():
        groups[c.get("group", "Other")] += 1
        if c.get("favourite"):
            favourites += 1
        if c.get("email"):
            with_email += 1

    print(f"  Total Contacts  : {total}")
    print(f"  Favourites ⭐   : {favourites}")
    print(f"  With Email      : {with_email}")
    print(f"\n  By Group:")
    for g, count in groups.items():
        bar = "█" * count
        print(f"    {g:<8} : {bar} ({count})")


# ══════════════════════════════════════════════
# 🗑️  CLEAR ALL CONTACTS
# ══════════════════════════════════════════════

def clear_all_contacts(contacts: dict) -> None:
    """Deletes ALL contacts after double confirmation."""
    print("\n─── Clear All Contacts ──────────────────────────")
    if not contacts:
        print("  📭 No contacts to clear.")
        return

    print(f"  ⚠️  This will permanently delete ALL {len(contacts)} contacts!")
    c1 = input("  Type 'DELETE' to confirm: ").strip()
    if c1 != "DELETE":
        print("  ↩️  Cancelled.")
        return
    c2 = input("  Are you absolutely sure? (yes/no): ").strip().lower()
    if c2 == "yes":
        contacts.clear()
        save_contacts(contacts)
        print("  ✅ All contacts deleted.")
    else:
        print("  ↩️  Cancelled.")


# ══════════════════════════════════════════════
# 🔧 HELPER FUNCTIONS
# ══════════════════════════════════════════════

def _find_matches(contacts: dict, query: str) -> list:
    """
    Smart search helper.
    If query looks like a phone number → search by phone.
    Otherwise              → search by name (case-insensitive partial match).
    Returns list of (phone, info) tuples.
    """
    cleaned_query = re.sub(r"[\s\-\(\)]", "", query)

    # Detect if it's numeric (phone search)
    if re.fullmatch(r"[\d+]{7,13}", cleaned_query):
        # Normalise the query for comparison
        norm = cleaned_query.lstrip("+").lstrip("91")
        norm = norm.lstrip("0")
        return [
            (ph, info) for ph, info in contacts.items()
            if norm in ph
        ]
    else:
        # Name search (partial, case-insensitive)
        return [
            (ph, info) for ph, info in contacts.items()
            if query.lower() in info["name"].lower()
        ]


def _print_contact(info: dict) -> None:
    """Pretty-prints a single contact's details."""
    fav = " ⭐" if info.get("favourite") else ""
    print(f"  ┌─ {info['name']}{fav}  [{info.get('group', 'Other')}]")
    print(f"  │  📞 {info['phone']}")
    if info.get("email"):
        print(f"  │  📧 {info['email']}")
    if info.get("address"):
        print(f"  │  🏠 {info['address']}")
    print("  └" + "─" * 38)


def clear_screen() -> None:
    """Clears the terminal screen."""
    os.system("cls" if os.name == "nt" else "clear")


# ══════════════════════════════════════════════
# 📌 MAIN MENU
# ══════════════════════════════════════════════

def show_menu() -> None:
    print("""
╔══════════════════════════════════════════════╗
║         📒  CONTACT MANAGER  📒              ║
╠══════════════════════════════════════════════╣
║  1. ➕  Add Contact                          ║
║  2. 🗑️   Delete Contact                      ║
║  3. 🔍  Search Contact                       ║
║  4. ✏️   Update Contact                       ║
║  5. 📋  View All Contacts                    ║
║  6. ⭐  Toggle Favourite                     ║
║  7. 📊  Statistics                           ║
║  8. 💣  Clear All Contacts                   ║
║  9. 🚪  Exit                                 ║
╚══════════════════════════════════════════════╝""")


def main() -> None:
    """Main application loop with full exception handling."""
    contacts = load_contacts()
    print("\n  Welcome to Contact Manager!")
    print(f"  {len(contacts)} contact(s) loaded.\n")

    # Map menu choices to functions
    actions = {
        "1": add_contact,
        "2": delete_contact,
        "3": search_contact,
        "4": update_contact,
        "5": view_all_contacts,
        "6": toggle_favourite,
        "7": show_statistics,
        "8": clear_all_contacts,
    }

    while True:
        try:
            show_menu()
            choice = input("  Enter your choice (1-9): ").strip()

            if choice == "9":
                print("\n  👋 Goodbye! Stay connected.\n")
                break
            elif choice in actions:
                actions[choice](contacts)
            else:
                print("  ❌ Invalid choice. Please enter a number from 1 to 9.")

        # ── Custom exceptions ──
        except ContactAlreadyExistsError as e:
            print(f"\n  ⚠️  Duplicate Contact: {e}")
        except ContactNotFoundError as e:
            print(f"\n  🔍 Not Found: {e}")
        except InvalidPhoneNumberError as e:
            print(f"\n  ❌ Invalid Phone: {e}")
        except InvalidEmailError as e:
            print(f"\n  ❌ Invalid Email: {e}")
        except EmptyNameError as e:
            print(f"\n  ❌ Empty Name: {e}")

        # ── Built-in exceptions ──
        except ValueError as e:
            print(f"\n  ❌ Value Error: {e}")
        except KeyboardInterrupt:
            print("\n\n  👋 Interrupted. Goodbye!\n")
            break
        except EOFError:
            print("\n  👋 Goodbye!\n")
            break
        except Exception as e:
            # Catch-all for unexpected errors
            print(f"\n  ❌ Unexpected error: {type(e).__name__}: {e}")

        input("\n  Press Enter to continue...")


# ══════════════════════════════════════════════
# 🚀 ENTRY POINT
# ══════════════════════════════════════════════
if __name__ == "__main__":
    main()