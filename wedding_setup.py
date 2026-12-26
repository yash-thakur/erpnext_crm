"""Relief Events Indian wedding operations setup.
Staff-only (6-10 employees). Clients and vendors do NOT use the software;
employees coordinate vendors internally and record WhatsApp/call updates.
Idempotent; run from after_migrate / after_install.
"""
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

STAGES = [
    "Enquiry (WhatsApp/Call)", "Requirements & Office Presentation",
    "Rough Quotation", "Site Visit & Visualisation",
    "Requirements Updated", "Meetings & Options Finalised 1-by-1",
    "Negotiation", "Price Finalised (Bharat Only)",
    "Advance Received (Spot/Parts)", "Vendor Date Booking & Price Finalisation",
    "Event Checklists Ready", "Pre-Event Decor Check",
    "During Event - On-Site Demands", "Props Return (Vendor/Godown)",
    "Missing Items Noted", "Extra Items - Additional Payment",
    "Wrap-Up & Success Closure", "Lost / Cancelled",
]
ROLES = ["Relief Owner", "Relief Coordinator", "Relief Decor Lead",
         "Relief Vendor Coordinator", "Relief Onsite Lead",
         "Relief Accounts Assistant", "Price Access"]

def _doc(dt, name, values):
    if frappe.db.exists(dt, name):
        return frappe.get_doc(dt, name)
    d = frappe.get_doc({"doctype": dt, **values})
    d.insert(ignore_permissions=True)
    return d

def setup():
    for role in ROLES:
        _doc("Role", role, {"role_name": role, "desk_access": 1})
    _custom_fields()
    _statuses()
    _price_privacy()
    _disable_portal()
    _workspace()
    _sample_data(); _cleanup_sample(); _gap_fields(); _dashboard(); _scripts()
    frappe.db.commit()
    frappe.clear_cache()

def _cf(fieldname, label, fieldtype="Data", options=None, permlevel=0):
    d = {"fieldname": fieldname, "label": label, "fieldtype": fieldtype, "permlevel": permlevel}
    if options:
        d["options"] = options
    return d

def _custom_fields():
    stage = "\n".join(STAGES)
    create_custom_fields({
        "CRM Lead": [
            _cf("relief_enquiry_source", "Enquiry Source", "Select", "WhatsApp\nCall\nWalk-in\nReference\nInstagram\nWebsite"),
            _cf("relief_wedding_date", "Wedding Date", "Date"),
            _cf("relief_venue", "Venue"), _cf("relief_city", "City"),
            _cf("relief_guest_count", "Guest Count", "Int"),
            _cf("relief_functions", "Functions (Haldi/Mehndi/Sangeet/Wedding/Reception)", "Small Text"),
            _cf("relief_meeting_status", "Meeting / Presentation Status", "Select", "Not Scheduled\nScheduled\nOffice Presentation Done\nSite Visit Done\nVisualisation Shared"),
            _cf("relief_site_visit_date", "Site Visit Date", "Date"),
            _cf("relief_whatsapp_notes", "WhatsApp / Call Notes (internal)", "Text"),
            _cf("relief_next_followup", "Next Follow-up", "Date"),
        ],
        "CRM Deal": [
            _cf("relief_stage", "Relief Stage", "Select", stage),
            _cf("relief_wedding_date", "Wedding Date", "Date"),
            _cf("relief_venue", "Venue"),
            _cf("relief_functions_finalised", "Functions Finalised 1-by-1", "Small Text"),
            _cf("relief_quotation_revision", "Quotation Revision", "Int"),
            _cf("relief_total_only", "Total-Only Quotation (no item prices)", "Check"),
            _cf("relief_price_finalised_bharat", "Price Finalised by Bharat", "Check"),
            _cf("relief_advance_received", "Advance Received", "Currency", permlevel=1),
            _cf("relief_balance", "Balance", "Currency", permlevel=1),
            _cf("relief_vendor_booking_status", "Vendor Booking Status", "Select", "Not Started\nDates Checking\nBooked\nPrice Finalised\nConfirmed on WhatsApp"),
            _cf("relief_checklist_status", "Checklist Status", "Select", "Not Ready\nIn Progress\nReady\nDecor Checked"),
            _cf("relief_missing_items", "Missing Items", "Small Text"),
            _cf("relief_extra_items", "Extra Items / Additional Payment", "Small Text"),
            _cf("relief_whatsapp_notes", "WhatsApp Notes (internal)", "Text"),
        ],
        "Quotation": [
            _cf("relief_revision", "Relief Revision", "Int"),
            _cf("relief_stage", "Relief Stage", "Select", stage),
            _cf("relief_total_only", "Total Only (blank total lines)", "Check"),
            _cf("relief_price_finalised_by", "Price Finalised By (Bharat only)"),
        ],
        "Project": [
            _cf("relief_stage", "Relief Stage", "Select", stage),
            _cf("relief_wedding_date", "Wedding Date", "Date"),
            _cf("relief_venue", "Venue"),
            _cf("relief_onsite_lead", "On-Site Lead (employee)"),
            _cf("relief_decor_check", "Pre-Event Decor Check", "Select", "Pending\nDone\nIssues Noted"),
            _cf("relief_client_confirmation", "On-Site Demand - Client Confirmed", "Check"),
            _cf("relief_bharat_confirmation", "On-Site Demand - Bharat Confirmed", "Check"),
            _cf("relief_props_return", "Props Return", "Select", "Pending\nReturned to Vendor\nReturned to Godown\nMissing Items Noted"),
            _cf("relief_missing_items", "Missing Items", "Small Text"),
            _cf("relief_extra_items", "Extra Items / Additional Payment", "Small Text"),
        ],
        "Task": [
            _cf("relief_category", "Relief Category", "Select", "Enquiry\nMeeting\nSite Visit\nQuotation Revision\nVendor Booking\nChecklist\nDecor Check\nDuring Event\nProps Return\nMissing/Extra Items\nWrap-Up"),
            _cf("relief_vendor", "Vendor (internal coordination)", "Link", "Supplier"),
            _cf("relief_confirmation_needed", "Needs Client + Bharat Confirmation", "Check"),
        ],
        "Supplier": [
            _cf("relief_internal_only", "Internal Only - Vendor Does Not Use Software", "Check"),
            _cf("relief_whatsapp", "Vendor WhatsApp"),
            _cf("relief_category", "Vendor Category", "Select", "Decor\nProps\nSound/Light\nPhoto/Video\nMakeup\nVenue\nTransport\nOther"),
        ],
        "Relief Vendor Booking": [
            _cf("relief_internal_coordinator", "Internal Coordinator (employee)"),
            _cf("relief_client_confirmation", "Client Confirmed", "Check"),
            _cf("relief_bharat_confirmation", "Bharat Confirmed", "Check"),
            _cf("relief_props_return", "Props Return", "Select", "Pending\nReturned to Vendor\nReturned to Godown\nMissing Items Noted"),
            _cf("relief_missing_items", "Missing Items", "Small Text"),
        ],
        "Relief Payment Collection": [
            _cf("relief_installment_no", "Installment No", "Int"),
            _cf("relief_due_stage", "Due Stage", "Select", "Advance on Booking\nPart Payment\nBefore Event\nOn Event Day\nExtra Items\nFinal Closure"),
        ],
    }, update=True)

def _statuses():
    for dt in ("CRM Lead Status", "CRM Deal Status"):
        if not frappe.db.exists("DocType", dt):
            continue
        for i, stage in enumerate(STAGES):
            if not frappe.db.exists(dt, stage):
                values = {"lead_status" if "Lead" in dt else "deal_status": stage}
                meta = frappe.get_meta(dt)
                if meta.has_field("position"):
                    values["position"] = i + 1
                try:
                    frappe.get_doc({"doctype": dt, **values}).insert(ignore_permissions=True)
                except Exception:
                    frappe.db.rollback()

def _price_privacy():
    # Price Access: Bharat only.
    for row in frappe.get_all("Has Role", filters={"role": "Price Access"}, fields=["name", "parent"]):
        if row.parent != "bharat@reliefevents.in":
            frappe.delete_doc("Has Role", row.name, ignore_permissions=True, force=True)
    if frappe.db.exists("User", "bharat@reliefevents.in"):
        user = frappe.get_doc("User", "bharat@reliefevents.in")
        for role in ("Price Access", "Relief Owner"):
            if role not in [r.role for r in user.roles]:
                user.append("roles", {"role": role})
        user.save(ignore_permissions=True)
    # Item Price: only Price Access / System Manager.
    frappe.db.delete("Custom DocPerm", {"parent": "Item Price"})
    for role in ("Price Access", "System Manager"):
        frappe.get_doc({"doctype": "Custom DocPerm", "parent": "Item Price",
                        "parenttype": "DocType", "parentfield": "permissions",
                        "role": role, "read": 1, "write": 1, "create": 1}).insert(ignore_permissions=True)
    # Price fields at permlevel 1, granted only to Price Access / System Manager.
    for dt, fields in {
        "Quotation": ["grand_total", "total", "net_total"],
        "Quotation Item": ["rate", "amount"],
        "Sales Invoice": ["grand_total", "total", "net_total"],
        "CRM Deal": ["deal_value", "annual_revenue"],
    }.items():
        if not frappe.db.exists("DocType", dt):
            continue
        for field in fields:
            if frappe.get_meta(dt).has_field(field):
                _doc("Property Setter", f"{dt}-{field}-permlevel",
                     {"doctype_or_field": "DocField", "doc_type": dt,
                      "field_name": field, "property": "permlevel", "value": "1"})
        for role in ("Price Access", "System Manager"):
            if not frappe.db.exists("Custom DocPerm", {"parent": dt, "role": role, "permlevel": 1}):
                frappe.get_doc({"doctype": "Custom DocPerm", "parent": dt,
                                "parenttype": "DocType", "parentfield": "permissions",
                                "role": role, "permlevel": 1, "read": 1, "write": 1}).insert(ignore_permissions=True)

def _disable_portal():
    # Clients/vendors do not use the software: no signup, no portal reliance.
    try:
        ws = frappe.get_doc("Website Settings")
        if ws.meta.has_field("disable_signup"):
            ws.disable_signup = 1
        ws.content = '[{"type":"header","data":{"text":"Indian Wedding Flow (Staff Only) - CRM Leads, Deals, Quotations, Projects, Vendor Bookings, Payments, Packing, Run Sheets","col":12}}]'; ws.flags.ignore_links = True; ws.insert(ignore_permissions=True) if ws.is_new() else ws.save(ignore_permissions=True)
    except Exception:
        frappe.db.rollback()
    try:
        ps = frappe.get_doc("Portal Settings")
        ps.default_role = None
        ps.menu = []
        ps.save(ignore_permissions=True)
    except Exception:
        frappe.db.rollback()
    for dt in ("Relief Client Portal Link", "Relief Client Requirement"):
        if frappe.db.exists("DocType", dt):
            frappe.db.delete("Custom DocPerm", {"parent": dt})
            frappe.get_doc({"doctype": "Custom DocPerm", "parent": dt,
                            "parenttype": "DocType", "parentfield": "permissions",
                            "role": "System Manager", "read": 1, "write": 1,
                            "create": 1, "delete": 1}).insert(ignore_permissions=True)

def _workspace():
    name = "Wedding Operations"
    links = [
        ("CRM Leads", "CRM Lead"), ("CRM Deals", "CRM Deal"),
        ("Quotations (Total Only)", "Quotation"), ("Projects", "Project"),
        ("Tasks / Checklists", "Task"), ("Vendor Bookings (Internal)", "Relief Vendor Booking"),
        ("Payment Collections", "Relief Payment Collection"),
        ("Packing Lists", "Relief Packing List"), ("Run Sheets", "Relief Run Sheet"),
        ("Customers", "Customer"), ("Vendors (Internal Only)", "Supplier"),
    ]
    if frappe.db.exists("Workspace", name):
        ws = frappe.get_doc("Workspace", name)
    else:
        ws = frappe.get_doc({"doctype": "Workspace", "title": name,
                             "label": name, "module": "Relief Events", "public": 1})
    ws.title = name
    ws.label = name
    ws.public = 1
    ws.links = []
    ws.append("links", {"type": "Card Break", "label": "Indian Wedding Flow (Staff Only)"})
    for label, dt in links:
        if frappe.db.exists("DocType", dt):
            ws.append("links", {"type": "Link", "label": label, "link_type": "DocType", "link_to": dt})
    ws.content = '[{"type":"header","data":{"text":"Indian Wedding Flow (Staff Only) - CRM Leads, Deals, Quotations, Projects, Vendor Bookings, Payments, Packing, Run Sheets","col":12}}]'; ws.flags.ignore_links = True; ws.insert(ignore_permissions=True) if ws.is_new() else ws.save(ignore_permissions=True)

def _sample_data():

    if not frappe.db.exists("CRM Lead", {"first_name": "SAMPLE", "last_name": "Wedding Enquiry"}):
        lead = frappe.get_doc({"doctype": "CRM Lead", "first_name": "SAMPLE",
            "last_name": "Wedding Enquiry", "relief_enquiry_source": "WhatsApp",
            "relief_venue": "SAMPLE Venue, Vapi", "relief_functions": "Haldi, Sangeet, Wedding",
            "relief_whatsapp_notes": "SAMPLE: enquiry on WhatsApp, office presentation next."})
        lead.insert(ignore_permissions=True)
    if not frappe.db.exists("Project", {"project_name": "SAMPLE - Indian Wedding"}):
        project = frappe.get_doc({"doctype": "Project", "project_name": "SAMPLE - Indian Wedding",
            "relief_stage": "Event Checklists Ready", "relief_venue": "SAMPLE Venue, Vapi",
            "relief_decor_check": "Pending", "relief_props_return": "Pending"})
        project.insert(ignore_permissions=True)
    else:
        project = frappe.get_doc("Project", {"project_name": "SAMPLE - Indian Wedding"})
    for subject, category in [
        ("SAMPLE - Vendor date booking (internal WhatsApp)", "Vendor Booking"),
        ("SAMPLE - Pre-event decor check", "Decor Check"),
        ("SAMPLE - Props return to vendor/godown, note missing", "Props Return"),
        ("SAMPLE - Extra items additional payment / closure", "Wrap-Up"),
    ]:
        if not frappe.db.exists("Task", {"subject": subject}):
            frappe.get_doc({"doctype": "Task", "subject": subject, "project": project.name,
                            "relief_category": category, "status": "Open"}).insert(ignore_permissions=True)


@frappe.whitelist()
def create_revision(name):
    src = frappe.get_doc("Quotation", name)
    doc = frappe.copy_doc(src)
    doc.relief_revision = (src.get("relief_revision") or 1) + 1
    doc.relief_stage = "Negotiation"
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return doc.name

@frappe.whitelist()
def make_instalments(name):
    q = frappe.get_doc("Quotation", name)
    total = q.grand_total or 0
    made = []
    for i, (pct, stage) in enumerate([(60, "Advance on Booking"), (30, "Before Event"), (10, "On Event Day")], 1):
        note = f"{name} instalment {i} {pct}%"
        if frappe.db.exists("Relief Payment Collection", {"notes": note}):
            continue
        d = frappe.get_doc({"doctype": "Relief Payment Collection", "customer": q.party_name, "quotation": name, "instalment_label": note, "percent": pct, "amount": total * pct / 100, "due_date": q.valid_till or q.transaction_date, "status": "Pending", "notes": note, "relief_instalment_no": i, "relief_due_stage": stage})
        d.insert(ignore_permissions=True)
        made.append(d.name)
    frappe.db.commit()
    return made

def on_quotation_update(doc, method=None):
    try:
        make_instalments(doc.name)
    except Exception:
        frappe.db.rollback()

def _dashboard():
    import json
    cards = [("Wedding Enquiries", "CRM Lead"), ("Wedding Deals", "CRM Deal"), ("Quotations Total Only", "Quotation"), ("Wedding Projects", "Project"), ("Wedding Tasks", "Task"), ("Vendor Bookings Internal", "Relief Vendor Booking"), ("Payment Collections", "Relief Payment Collection")]
    for label, dt in cards:
        if not frappe.db.exists("Number Card", label):
            try:
                frappe.get_doc({"doctype": "Number Card", "label": label, "document_type": dt, "function": "Count", "is_public": 1, "module": "Relief Events"}).insert(ignore_permissions=True)
            except Exception:
                frappe.db.rollback()
    if not frappe.db.exists("Workspace", "Wedding Operations"):
        return
    ws = frappe.get_doc("Workspace", "Wedding Operations")
    ws.shortcuts = []
    for label, dt in cards:
        ws.append("shortcuts", {"type": "DocType", "link_to": dt, "label": label})
    ws.number_cards = []
    for label, dt in cards:
        if frappe.db.exists("Number Card", label):
            ws.append("number_cards", {"number_card_name": label, "label": label})
    blocks = [{"type": "header", "data": {"text": "Indian Wedding Flow (Staff Only)", "col": 12}}]
    blocks += [{"type": "number_card", "data": {"number_card_name": label, "col": 4}} for label, dt in cards]
    blocks += [{"type": "shortcut", "data": {"shortcut_name": label, "col": 3}} for label, dt in cards]
    ws.content = json.dumps(blocks)
    ws.flags.ignore_links = True
    try:
        ws.save(ignore_permissions=True)
    except Exception as e:
        frappe.db.rollback(); print("dashboard skipped", e)

def _scripts():
    script = "frappe.ui.form.on('Quotation',{refresh(frm){frm.add_custom_button('Create Revision',()=>frappe.call({method:'relief_events.wedding_setup.create_revision',args:{name:frm.doc.name},callback:r=>frappe.set_route('Form','Quotation',r.message)}));frm.add_custom_button('Generate 60-30-10 Instalments',()=>frappe.call({method:'relief_events.wedding_setup.make_instalments',args:{name:frm.doc.name},callback:()=>frappe.msgprint('Instalments generated')}));}});"
    if not frappe.db.exists("Client Script", "Relief Quotation Revision"):
        frappe.get_doc({"doctype": "Client Script", "name": "Relief Quotation Revision", "dt": "Quotation", "view": "Form", "enabled": 1, "script": script}).insert(ignore_permissions=True)
    if frappe.db.exists("Server Script", "Relief Quotation Instalments"):
        frappe.delete_doc("Server Script", "Relief Quotation Instalments", force=True, ignore_permissions=True)

def _cleanup_sample():
    for dt, filters in [("CRM Lead", {"first_name": "SAMPLE"}), ("Project", {"project_name": "SAMPLE - Indian Wedding"})]:
        rows = frappe.db.get_all(dt, filters=filters, fields=["name"], order_by="creation asc")
        for r in rows[1:]:
            try:
                frappe.delete_doc(dt, r.name, force=True, ignore_permissions=True)
            except Exception:
                frappe.db.rollback()
    rows = frappe.db.get_all("Task", filters={"subject": ["like", "SAMPLE -%"]}, fields=["name", "subject"], order_by="creation asc")
    seen = set()
    for r in rows:
        if r.subject in seen:
            try:
                frappe.delete_doc("Task", r.name, force=True, ignore_permissions=True)
            except Exception:
                frappe.db.rollback()
        seen.add(r.subject)

def _gap_fields():
    f = {"CRM Deal": [{"fieldname": "relief_visualisation_notes", "label": "Site Visit Visualisation Notes", "fieldtype": "Small Text"}, {"fieldname": "relief_negotiation_notes", "label": "Negotiation Notes", "fieldtype": "Small Text"}, {"fieldname": "relief_advance_mode", "label": "Advance Mode (Spot/Parts)", "fieldtype": "Select", "options": "Spot\nParts\nSpot + Parts"}, {"fieldname": "relief_wrapup_notes", "label": "Wrap-Up / Success Closure Notes", "fieldtype": "Small Text"}], "Project": [{"fieldname": "relief_during_flow", "label": "During Event Flow", "fieldtype": "Small Text"}, {"fieldname": "relief_onsite_demands", "label": "On-Site Demands (Client+Bharat Confirm)", "fieldtype": "Small Text"}, {"fieldname": "relief_wrapup_notes", "label": "Wrap-Up / Success Closure Notes", "fieldtype": "Small Text"}]}
    try:
        create_custom_fields(f, update=True)
    except Exception as e:
        frappe.db.rollback(); print("gap fields skipped", e)


# --- Leftover fixes: login logo, instalment due dates, Wedding Deals card ---
from frappe.utils import add_days, getdate, nowdate


def _event_date(doc):
    for field in ("relief_wedding_date", "wedding_date", "event_date", "relief_event_date"):
        if doc.get(field):
            return getdate(doc.get(field))
    party = (doc.get("party_name") or doc.get("customer_name") or "").strip().lower()
    token = party.split()[0] if party else ""
    for dt in ("CRM Deal", "Project"):
        try:
            meta = frappe.get_meta(dt)
            if not meta.has_field("relief_wedding_date"):
                continue
            fields = ["name", "relief_wedding_date"] + [
                f for f in ("organization", "customer", "relief_customer", "project_name", "lead_name", "deal_owner")
                if meta.has_field(f)
            ]
            rows = frappe.get_all(dt, filters={"relief_wedding_date": ["is", "set"]}, fields=fields, order_by="relief_wedding_date asc")
            matches = [r for r in rows if token and any(token in str(v).lower() for v in r.values() if v)]
            for row in matches:
                if getdate(row.relief_wedding_date) >= getdate(nowdate()):
                    return getdate(row.relief_wedding_date)
            if matches:
                return getdate(matches[-1].relief_wedding_date)
        except Exception as e:
            frappe.db.rollback()
            print("event date lookup skipped", dt, e)
    return getdate(doc.get("valid_till")) if doc.get("valid_till") else getdate(nowdate())


def _instalment_due_dates(doc):
    event = _event_date(doc)
    return {1: nowdate(), 2: add_days(event, -20), 3: event}


def make_instalments(doc, method=None):
    if doc.get("docstatus") == 2 or not doc.get("grand_total"):
        return
    if not frappe.db.exists("DocType", "Relief Payment Collection"):
        return
    due_dates = _instalment_due_dates(doc)
    for i, pct in enumerate((60, 30, 10), start=1):
        note = f"Instalment {i} ({pct}%) for {doc.name}"
        existing = frappe.db.get_value("Relief Payment Collection", {"notes": note}, ["name", "due_date", "status"], as_dict=True)
        if existing:
            # Repair legacy records that all carried the quotation valid-till date.
            if existing.status == "Pending" and doc.get("valid_till") and str(existing.due_date) == str(doc.get("valid_till")):
                frappe.db.set_value("Relief Payment Collection", existing.name, "due_date", due_dates[i])
            continue
        frappe.get_doc({
            "doctype": "Relief Payment Collection",
            "customer": doc.get("party_name") or doc.get("customer_name"),
            "quotation": doc.name,
            "amount": round(float(doc.grand_total) * pct / 100, 2),
            "due_date": due_dates[i],
            "status": "Pending",
            "notes": note,
        }).insert(ignore_permissions=True)


def _ensure_read_permission(doctype, roles):
    if not frappe.db.exists("DocType", doctype):
        return
    if not frappe.db.exists("Custom DocPerm", {"parent": doctype}):
        for perm in frappe.get_all("DocPerm", filters={"parent": doctype}, fields=["*"]):
            values = {k: v for k, v in perm.items() if k not in ("name", "creation", "modified", "modified_by", "owner", "idx", "docstatus", "parent", "parentfield", "parenttype")}
            frappe.get_doc({"doctype": "Custom DocPerm", "parent": doctype, "parentfield": "permissions", "parenttype": "DocType", **values}).insert(ignore_permissions=True)
    for role in roles:
        if not frappe.db.exists("Role", role):
            continue
        name = frappe.db.get_value("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}, "name")
        if name:
            frappe.db.set_value("Custom DocPerm", name, {"read": 1, "report": 1, "print": 1, "export": 1})
        else:
            frappe.get_doc({"doctype": "Custom DocPerm", "parent": doctype, "parentfield": "permissions", "parenttype": "DocType", "role": role, "permlevel": 0, "read": 1, "report": 1, "print": 1, "export": 1, "select": 1}).insert(ignore_permissions=True)


def _leftover_fixes():
    logo = "/files/relief-events-logo.png"
    for field in ("app_logo", "favicon", "splash_image"):
        try:
            if frappe.get_meta("Website Settings").has_field(field):
                frappe.db.set_single_value("Website Settings", field, logo)
        except Exception as e:
            frappe.db.rollback()
            print("website logo skipped", field, e)
    # Existing pending instalments: 60% today (confirmation), 30% event-20d, 10% event day.
    try:
        rows = frappe.get_all("Relief Payment Collection", filters={"status": "Pending", "notes": ["like", "Instalment %"]}, fields=["name", "due_date", "notes", "quotation"])
        for row in rows:
            if not row.quotation or not frappe.db.exists("Quotation", row.quotation):
                continue
            try:
                number = int(str(row.notes).split()[1])
            except Exception:
                continue
            quotation = frappe.get_doc("Quotation", row.quotation)
            if quotation.get("valid_till") and str(row.due_date) == str(quotation.get("valid_till")):
                frappe.db.set_value("Relief Payment Collection", row.name, "due_date", _instalment_due_dates(quotation)[number])
    except Exception as e:
        frappe.db.rollback()
        print("instalment date repair skipped", e)
    roles = ["Relief Owner", "Relief Manager", "Relief Coordinator", "Sales Manager", "Sales User", "System Manager"]
    for doctype in ("CRM Deal", "Quotation", "Sales Order"):
        try:
            _ensure_read_permission(doctype, roles)
        except Exception as e:
            frappe.db.rollback()
            print("card permission skipped", doctype, e)
    try:
        if frappe.db.exists("Number Card", "Wedding Deals"):
            card = frappe.get_doc("Number Card", "Wedding Deals")
            card.is_public = 1
            have = {r.role for r in card.get("roles") or []}
            for role in roles:
                if role not in have and frappe.db.exists("Role", role):
                    card.append("roles", {"role": role})
            card.save(ignore_permissions=True)
    except Exception as e:
        frappe.db.rollback()
        print("Wedding Deals card skipped", e)
    frappe.clear_cache()
    frappe.db.commit()


_setup_before_leftover_fixes = setup


def setup():
    _setup_before_leftover_fixes()
    _leftover_fixes()


# Corrected signatures/notes matching the original make_instalments(name).
_ensure_read_permission_v1 = _ensure_read_permission


def _ensure_read_permission(doctype, roles):
    if not frappe.db.exists("DocType", doctype):
        return
    if not frappe.db.exists("Custom DocPerm", {"parent": doctype, "permlevel": 0}):
        for perm in frappe.get_all("DocPerm", filters={"parent": doctype, "permlevel": 0}, fields=["*"]):
            values = {k: v for k, v in perm.items() if k not in ("name", "creation", "modified", "modified_by", "owner", "idx", "docstatus", "parent", "parentfield", "parenttype")}
            frappe.get_doc({"doctype": "Custom DocPerm", "parent": doctype, "parentfield": "permissions", "parenttype": "DocType", **values}).insert(ignore_permissions=True)
    _ensure_read_permission_v1(doctype, roles)


@frappe.whitelist()
def make_instalments(name, method=None):
    doc = frappe.get_doc("Quotation", name.name if hasattr(name, "name") else name)
    if doc.get("docstatus") == 2 or not doc.get("grand_total"):
        return []
    due_dates = _instalment_due_dates(doc)
    made = []
    for i, (pct, stage) in enumerate([(60, "Advance on Booking"), (30, "Before Event"), (10, "On Event Day")], start=1):
        note = f"{doc.name} instalment {i} {pct}%"
        existing = frappe.db.get_value("Relief Payment Collection", {"notes": note}, ["name", "due_date", "status"], as_dict=True)
        if existing:
            if existing.status == "Pending" and doc.get("valid_till") and str(existing.due_date) == str(doc.get("valid_till")):
                frappe.db.set_value("Relief Payment Collection", existing.name, "due_date", due_dates[i])
            continue
        made.append(frappe.get_doc({
            "doctype": "Relief Payment Collection", "customer": doc.party_name,
            "quotation": doc.name, "amount": round(float(doc.grand_total) * pct / 100, 2),
            "due_date": due_dates[i], "status": "Pending", "notes": note,
            "relief_installment_no": i, "relief_due_stage": stage,
        }).insert(ignore_permissions=True).name)
    frappe.db.commit()
    return made


def _repair_existing_instalments():
    rows = frappe.get_all("Relief Payment Collection", filters={"status": "Pending", "notes": ["like", "% instalment %"]}, fields=["name", "due_date", "notes", "quotation"])
    for row in rows:
        if not row.quotation or not frappe.db.exists("Quotation", row.quotation):
            continue
        try:
            number = int(str(row.notes).split(" instalment ")[1].split()[0])
        except Exception:
            continue
        quotation = frappe.get_doc("Quotation", row.quotation)
        if quotation.get("valid_till") and str(row.due_date) == str(quotation.get("valid_till")):
            frappe.db.set_value("Relief Payment Collection", row.name, "due_date", _instalment_due_dates(quotation)[number])
    frappe.db.commit()


_setup_with_leftover_fixes = setup


def setup():
    _setup_with_leftover_fixes()
    _repair_existing_instalments()


# The original setup can deadlock on tabUser during migrate (concurrent
# backend); never let that block the leftover fixes or fail the migrate.
_setup_chain = setup


def setup():
    try:
        _setup_chain()
    except Exception as e:
        frappe.db.rollback()
        print("wedding setup chain skipped after error:", e)
    _leftover_fixes()
    _repair_existing_instalments()


# Event date lives on the quotation (27-28 Jan 2027 for Nikunj); instalment
# 2 is event-20d and instalment 3 is the event day, not valid_till.
def _ensure_event_date_fields():
    for fieldname, label in (("relief_event_date", "Event Date"), ("relief_event_end_date", "Event End Date")):
        if not frappe.db.exists("Custom Field", {"dt": "Quotation", "fieldname": fieldname}):
            frappe.get_doc({"doctype": "Custom Field", "dt": "Quotation", "fieldname": fieldname, "label": label, "fieldtype": "Date", "insert_after": "valid_till"}).insert(ignore_permissions=True)
    frappe.clear_cache(doctype="Quotation")
    for name in frappe.get_all("Quotation", filters={"party_name": ["like", "%Nikunj%"]}, pluck="name"):
        if not frappe.db.get_value("Quotation", name, "relief_event_date"):
            frappe.db.set_value("Quotation", name, {"relief_event_date": "2027-01-27", "relief_event_end_date": "2027-01-28"}, update_modified=False)
    frappe.db.commit()


def _repair_existing_instalments():
    _ensure_event_date_fields()
    rows = frappe.get_all("Relief Payment Collection", filters={"status": "Pending", "notes": ["like", "% instalment %"]}, fields=["name", "due_date", "notes", "quotation"])
    for row in rows:
        if not row.quotation or not frappe.db.exists("Quotation", row.quotation):
            continue
        try:
            number = int(str(row.notes).split(" instalment ")[1].split()[0])
        except Exception:
            continue
        quotation = frappe.get_doc("Quotation", row.quotation)
        target = _instalment_due_dates(quotation)[number]
        if number == 1 and not (quotation.get("valid_till") and str(row.due_date) == str(quotation.get("valid_till"))):
            continue  # confirmation date is frozen once set
        if str(row.due_date) != str(target):
            frappe.db.set_value("Relief Payment Collection", row.name, "due_date", target)
    frappe.db.commit()


# Number Card has no roles child table in this Frappe version; commit each
# stage so a card error cannot roll back logo/permissions.
def _leftover_fixes():
    logo = "/files/relief-events-logo.png"
    for field in ("app_logo", "favicon", "splash_image"):
        try:
            if frappe.get_meta("Website Settings").has_field(field):
                frappe.db.set_single_value("Website Settings", field, logo)
        except Exception as e:
            frappe.db.rollback()
            print("website logo skipped", field, e)
    frappe.db.commit()
    roles = ["Relief Owner", "Relief Manager", "Relief Coordinator", "Sales Manager", "Sales User", "System Manager"]
    for doctype in ("CRM Deal", "Quotation", "Sales Order"):
        try:
            _ensure_read_permission(doctype, roles)
            frappe.db.commit()
        except Exception as e:
            frappe.db.rollback()
            print("card permission skipped", doctype, e)
    try:
        if frappe.db.exists("Number Card", "Wedding Deals"):
            frappe.db.set_value("Number Card", "Wedding Deals", "is_public", 1)
            frappe.db.commit()
    except Exception as e:
        frappe.db.rollback()
        print("Wedding Deals card skipped", e)
    frappe.clear_cache()
