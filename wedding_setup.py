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


# --- Quotation working + sample-PDF layout ---
# Property Setters for permlevel were created without property_type, so
# meta applied them as strings and every Quotation list/form/print crashed
# with TypeError: '>' not supported between 'str' and 'int'.
def _fix_permlevel_property_setters():
    for name in frappe.get_all("Property Setter", filters={"property": "permlevel"}, pluck="name"):
        frappe.db.set_value("Property Setter", name, "property_type", "Int", update_modified=False)
    frappe.clear_cache()
    frappe.db.commit()


_RELIEF_SECTIONS = [
    ("Essential (Both Days)", [("3D Welcome", "4*8 FT", "7", "2"), ("Welcome Signboard", "3*6 FT", "1", "2"), ("Main Gate", "12*12 FT", "1", "2"), ("Hospitality Desk", "10*3 FT", "1", "2"), ("LED Par Lights", "", "30", "2"), ("Ganesh Idol", "", "1", "2")]),
    ("Carnival & Haldi (Day 1)", [("Function Signboard", "3*5 FT", "3", "1"), ("Gate Walkway", "12*20 FT", "1", "1"), ("Couple Seating", "12*16 FT", "1", "1"), ("Carpet (Haldi)", "10*10 FT", "1", "1"), ("Couple Sofa", "", "1", "1"), ("Urli", "", "2", "1"), ("Indian Seatings", "", "6", "1"), ("Shade Drapes", "50*20 FT", "2", "1"), ("Game Shade", "40*40 FT", "1", "1"), ("Photobooth", "10*10 FT", "1", "1"), ("Chairs with Bow", "", "200", "1"), ("Genda Flowers", "", "10 KG", "1"), ("Stairs (Rajwadi)", "", "1", "1"), ("Genset", "62 KV", "1", "1")]),
    ("Sangeet", [("Mirror", "3*6 FT", "1", "1"), ("Gate", "8*140 FT", "1", "1"), ("Stage", "20*32 FT", "1", "1"), ("Console", "", "5", "1"), ("Couple Sofa (Gardening)", "", "1", "1"), ("Photobooth", "10*10 FT", "1", "1"), ("Candles", "", "50", "1"), ("Mattresses", "", "80", "1"), ("Round Tables", "", "10", "1"), ("Dunlop Sofas", "", "12", "1"), ("LED Lights", "", "60", "1"), ("Ground Lights", "", "40", "1"), ("Genset", "125 KV", "1", "1")]),
    ("Ritual", [("Stage (Groom)", "10*10 FT", "2", "1"), ("Flex (Bride)", "10*10 FT", "1", "1"), ("Indian Seating", "", "2", "1"), ("Chairs", "", "150", "1"), ("Bajot Patla", "", "4", "1"), ("Shade", "30*40 FT", "1", "1"), ("Gazebo", "", "4", "1"), ("Coolers", "", "8", "1"), ("Tables with Frill", "", "5", "1"), ("Genset", "62 KV", "1", "1")]),
    ("Varmaala", [("Platform", "10*10 FT", "1", "1"), ("Mirror Walkway", "4*20 FT", "1", "1"), ("Garlands", "", "2", "1"), ("Floral Chaddar", "", "1", "1")]),
    ("Wedding", [("Gate", "8*120 FT", "1", "1"), ("Phera Mandap", "24*24 FT", "1", "1"), ("Chandeliers", "16*16 FT", "1", "1"), ("Tree Drape", "", "1", "1"), ("Photobooth", "10*10 FT", "1", "1"), ("Couple Chairs", "", "6", "1"), ("Gazebo", "12*12 FT", "3", "1"), ("Gazebo Dunlop", "", "9", "1"), ("Chauri", "", "4", "1"), ("Golden Props", "", "1", "1"), ("Bajot Patla (Hawan)", "", "5", "1"), ("Mattresses", "", "10", "1"), ("Dunlop Sofas", "", "12", "1"), ("Chairs", "", "200", "1"), ("Round Tables", "", "10", "1"), ("LED Lights", "", "40", "1"), ("Ground Lights", "", "70", "1"), ("Genset", "125 KV", "1", "1")]),
]


def _ensure_quotation_fields_and_data():
    for fieldname, label in (("relief_venue", "Venue"), ("relief_client_phone", "Client Phone")):
        if not frappe.db.exists("Custom Field", {"dt": "Quotation", "fieldname": fieldname}):
            frappe.get_doc({"doctype": "Custom Field", "dt": "Quotation", "fieldname": fieldname, "label": label, "fieldtype": "Data", "insert_after": "relief_event_end_date"}).insert(ignore_permissions=True)
    frappe.clear_cache(doctype="Quotation")
    for name in frappe.get_all("Quotation", filters={"party_name": ["like", "%Nikunj%"]}, pluck="name"):
        doc = frappe.get_doc("Quotation", name)
        doc.relief_venue = doc.get("relief_venue") or "Praveg Resort, Kachigam"
        doc.relief_client_phone = doc.get("relief_client_phone") or "9820113581"
        text = " ".join((r.description or "") for r in doc.items)
        if "3D Welcome" not in text or "Varmaala" not in " ".join((r.item_name or "") for r in doc.items):
            total = float(doc.grand_total or 0)
            item_code = doc.items[0].item_code if doc.items else None
            if not item_code:
                if not frappe.db.exists("Item", "Relief Wedding Package"):
                    frappe.get_doc({"doctype": "Item", "item_code": "Relief Wedding Package", "item_name": "Relief Wedding Package", "item_group": "Services", "stock_uom": "Nos", "is_stock_item": 0}).insert(ignore_permissions=True)
                item_code = "Relief Wedding Package"
            doc.items = []
            for idx, (section, rows) in enumerate(_RELIEF_SECTIONS):
                doc.append("items", {"item_code": item_code, "item_name": section, "description": "\n".join("|".join(r) for r in rows), "qty": 1, "rate": total if idx == 0 else 0, "uom": "Nos"})
        doc.flags.ignore_permissions = True
        doc.save(ignore_permissions=True)
    frappe.db.commit()


_RELIEF_QUOTATION_HTML = """
<style>
@page { size: A4; margin: 12mm 12mm 14mm 12mm; }
body { font-family: Arial, Helvetica, sans-serif; color: #000; font-size: 11px; }
.head { text-align: center; border-bottom: 2px solid #000; padding-bottom: 8px; margin-bottom: 10px; }
.head img { height: 72px; }
.head h1 { font-size: 26px; letter-spacing: 4px; margin: 2px 0 0 0; }
.head .tag { font-style: italic; font-size: 12px; }
.head .addr { font-size: 11px; margin-top: 4px; line-height: 1.5; }
.meta { width: 100%; border-collapse: collapse; margin-bottom: 10px; }
.meta td { vertical-align: top; padding: 2px 4px; }
.meta .lbl { font-weight: bold; width: 90px; }
table.items { width: 100%; border-collapse: collapse; }
table.items th, table.items td { border: 1px solid #000; padding: 4px 6px; }
table.items th { background: #eee; text-align: center; }
table.items td.c { text-align: center; }
tr.section td { font-weight: bold; background: #ddd; }
.total { margin-top: 14px; font-size: 13px; }
.total table { width: 100%; border-collapse: collapse; }
.total td { border: 1px solid #000; padding: 6px 8px; }
.terms { margin-top: 14px; line-height: 1.6; }
.sign { width: 100%; margin-top: 44px; }
.sign td { width: 50%; vertical-align: top; }
</style>
<div class="head">
  <img src="/files/relief-events-logo.png">
  <h1>RELIEF EVENTS</h1>
  <div class="tag">Your satisfaction, our passion</div>
  <div class="addr">813, A Wing, Sonorous, Vapi - 396191<br>8758787377 / 9510514949 &nbsp;|&nbsp; info@reliefevents.in</div>
</div>
<table class="meta">
  <tr><td class="lbl">Client:</td><td>{{ doc.party_name or doc.customer_name or '' }}{% if doc.get('relief_client_phone') or doc.get('contact_mobile') %} &nbsp;({{ doc.get('relief_client_phone') or doc.get('contact_mobile') }}){% endif %}</td><td class="lbl">Quotation:</td><td>{{ doc.name }}</td></tr>
  <tr><td class="lbl">Venue:</td><td>{{ doc.get('relief_venue') or '' }}</td><td class="lbl">Date:</td><td>{{ frappe.utils.formatdate(doc.transaction_date) if doc.transaction_date else '' }}</td></tr>
  <tr><td class="lbl">Event:</td><td colspan="3">{% if doc.get('relief_event_date') %}{{ frappe.utils.formatdate(doc.relief_event_date) }}{% if doc.get('relief_event_end_date') %} to {{ frappe.utils.formatdate(doc.relief_event_end_date) }}{% endif %}{% endif %}</td></tr>
</table>
<table class="items">
  <thead><tr><th style="width:8%">Sr. No.</th><th>Particular</th><th style="width:16%">Size</th><th style="width:12%">Qnty</th><th style="width:10%">Days</th></tr></thead>
  <tbody>
  {% set ns = namespace(n=0) %}
  {% for row in doc.items %}
    <tr class="section"><td colspan="5">{{ row.item_name or row.item_code }}</td></tr>
    {% for line in (row.description or '').split('\n') if '|' in line %}
      {% set parts = line.split('|') %}{% set ns.n = ns.n + 1 %}
      <tr><td class="c">{{ ns.n }}</td><td>{{ parts[0] }}</td><td class="c">{{ parts[1] if parts|length > 1 else '' }}</td><td class="c">{{ parts[2] if parts|length > 2 else '' }}</td><td class="c">{{ parts[3] if parts|length > 3 else '' }}</td></tr>
    {% endfor %}
  {% endfor %}
  </tbody>
</table>
<div class="total"><table>
  <tr><td><b>Total Package Price</b> (To be confirmed)</td><td style="width:28%">&#8377; ____________</td></tr>
  <tr><td>60% Advance on Confirmation</td><td>&#8377; ____________</td></tr>
  <tr><td>30% Before 20 Days of Event</td><td>&#8377; ____________</td></tr>
  <tr><td>10% On Event Day</td><td>&#8377; ____________</td></tr>
</table></div>
<div class="terms"><b>Terms &amp; Conditions:</b>
<ol>
<li>Room and food for the Relief Events team to be arranged by the client.</li>
<li>Last-moment changes / additions cannot be assured.</li>
<li>We are not responsible for power or technical failures beyond our control.</li>
<li>Please have patience and co-operate with our team during the event.</li>
</ol></div>
<table class="sign"><tr><td>Client Signature<br><br>______________________<br>{{ doc.party_name or '' }}</td><td style="text-align:right">For Relief Events<br><br>______________________<br>Bharat Thakur<br>Founder</td></tr></table>
"""


def _ensure_relief_quotation_print_format():
    if frappe.db.exists("Print Format", "Relief Quotation"):
        pf = frappe.get_doc("Print Format", "Relief Quotation")
    else:
        pf = frappe.get_doc({"doctype": "Print Format", "name": "Relief Quotation"})
    pf.doc_type = "Quotation"
    pf.module = "Relief Events" if frappe.db.exists("Module Def", "Relief Events") else pf.get("module")
    pf.custom_format = 1
    pf.print_format_type = "Jinja"
    pf.html = _RELIEF_QUOTATION_HTML
    pf.css = ""
    pf.flags.ignore_permissions = True
    pf.save(ignore_permissions=True)
    if not frappe.db.exists("Property Setter", {"doc_type": "Quotation", "property": "default_print_format"}):
        frappe.get_doc({"doctype": "Property Setter", "doc_type": "Quotation", "doctype_or_field": "DocType", "property": "default_print_format", "property_type": "Data", "value": "Relief Quotation"}).insert(ignore_permissions=True)
    else:
        frappe.db.set_value("Property Setter", {"doc_type": "Quotation", "property": "default_print_format"}, "value", "Relief Quotation", update_modified=False)
    frappe.clear_cache()
    frappe.db.commit()


_setup_before_quotation_fix = setup


def setup():
    _setup_before_quotation_fix()
    for fn in (_fix_permlevel_property_setters, _ensure_quotation_fields_and_data, _ensure_relief_quotation_print_format):
        try:
            fn()
        except Exception as e:
            frappe.db.rollback()
            print("quotation fix skipped", fn.__name__, e)


# --- Quotation item autocomplete / quick add ---
def _ensure_item_autocomplete():
    # Editable section/size/days on Quotation Item grid rows.
    for fieldname, label, fieldtype in (("relief_section", "Section", "Data"), ("relief_size", "Size", "Data"), ("relief_days", "Days", "Data")):
        if not frappe.db.exists("Custom Field", {"dt": "Quotation Item", "fieldname": fieldname}):
            frappe.get_doc({"doctype": "Custom Field", "dt": "Quotation Item", "fieldname": fieldname, "label": label, "fieldtype": fieldtype, "insert_after": "description", "in_list_view": 1, "columns": 2}).insert(ignore_permissions=True)
    # Item link search needs read/select permission for quotation roles.
    _ensure_read_permission("Item", ["Relief Owner", "Relief Manager", "Relief Coordinator", "Sales Manager", "Sales User", "System Manager", "Stock User"])
    # Seed every function particular (and section) as a searchable Item so
    # typing in item_code/item_name shows suggestions immediately.
    if not frappe.db.exists("Item Group", "Services"):
        frappe.get_doc({"doctype": "Item Group", "item_group_name": "Services", "parent_item_group": "All Item Groups"}).insert(ignore_permissions=True)
    names = []
    for section, rows in _RELIEF_SECTIONS:
        names.append((section, section, ""))
        for particular, size, qty, days in rows:
            names.append((particular, section, size))
    for item_name, section, size in names:
        code = item_name
        if not frappe.db.exists("Item", code):
            frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": item_name, "item_group": "Services", "stock_uom": "Nos", "is_stock_item": 0, "is_sales_item": 1, "standard_rate": 0, "description": (section + (" | " + size if size else ""))}).insert(ignore_permissions=True)
        else:
            frappe.db.set_value("Item", code, {"item_name": item_name, "disabled": 0, "is_sales_item": 1}, update_modified=False)
    # Quick-add client script: button inserts a blank particular row and
    # focuses item_code so the autocomplete dropdown opens on typing.
    script = """frappe.ui.form.on('Quotation', {refresh(frm){ if(!frm._relief_quick){ frm._relief_quick=1; frm.add_custom_button('Quick Add Particular', () => { const row = frm.add_child('items'); frm.refresh_field('items'); setTimeout(() => { const grid = frm.fields_dict.items.grid; const grow = grid.grid_rows_by_docname[row.name]; if(grow){ grow.toggle_view(true); const f = grow.columns && grow.columns.item_code; if(f && f.field){ f.field.$input && f.field.$input.focus(); } } }, 300); }); } }});"""
    if frappe.db.exists("Client Script", "Relief Quotation Quick Add"):
        cs = frappe.get_doc("Client Script", "Relief Quotation Quick Add")
    else:
        cs = frappe.get_doc({"doctype": "Client Script", "name": "Relief Quotation Quick Add"})
    cs.dt = "Quotation"; cs.view = "Form"; cs.enabled = 1; cs.script = script
    cs.flags.ignore_permissions = True; cs.save(ignore_permissions=True)
    frappe.clear_cache()
    frappe.db.commit()


_setup_before_item_fix = setup


def setup():
    _setup_before_item_fix()
    try:
        _ensure_item_autocomplete()
    except Exception as e:
        frappe.db.rollback()
        print("item autocomplete skipped", e)


# Existing section descriptions are semicolon-separated rows; expand all 65.
_RELIEF_QUOTATION_HTML = (_RELIEF_QUOTATION_HTML
    .replace("doc.party_name or doc.customer_name", "doc.customer_name or doc.party_name")
    .replace("(row.description or '').split('\\n') if '|' in line", "(row.description or '').replace(';', '\\n').split('\\n') if '|' in line and not line.strip().startswith(('Venue:', 'Event:', 'Mobile:'))")
    .replace("<tr class=\"section\"><td colspan=\"5\">{{ row.item_name or row.item_code }}</td></tr>", "{% if 'Complete Event Package' not in (row.item_name or '') %}<tr class=\"section\"><td colspan=\"5\">{{ row.item_name or row.item_code }}</td></tr>{% endif %}"))


def _fix_quick_add_script():
    script = "frappe.ui.form.on('Quotation', {refresh(frm){ frm.add_custom_button('Quick Add Particular', () => { const row = frm.add_child('items'); frm.refresh_field('items'); setTimeout(() => { const g = frm.fields_dict.items.grid.grid_rows_by_docname[row.name]; if(g){ g.toggle_view(true); const c = g.columns && g.columns.item_code; if(c && c.field && c.field.$input) c.field.$input.focus(); } }, 300); }); }});"
    if frappe.db.exists("Client Script", "Relief Quotation Quick Add"):
        frappe.db.set_value("Client Script", "Relief Quotation Quick Add", {"script": script, "enabled": 1}, update_modified=False)
        frappe.clear_cache()
        frappe.db.commit()


_setup_before_print_v2 = setup


def setup():
    _setup_before_print_v2()
    for fn in (_ensure_relief_quotation_print_format, _fix_quick_add_script):
        try:
            fn()
        except Exception as e:
            frappe.db.rollback()
            print("quotation v2 skipped", fn.__name__, e)


def _normalize_quotation_descriptions():
    for name in frappe.get_all("Quotation", pluck="name"):
        doc = frappe.get_doc("Quotation", name)
        changed = False
        rows = []
        for row in doc.items:
            if "Complete Event Package" in (row.item_name or ""):
                changed = True
                continue
            desc = (row.description or "").replace(";", chr(10))
            lines = [l.strip() for l in desc.split(chr(10)) if l.strip() and not l.strip().startswith(("Venue:", "Event:", "Mobile:"))]
            new_desc = chr(10).join(lines)
            if new_desc != (row.description or ""):
                row.description = new_desc
                changed = True
            rows.append(row)
        if changed:
            doc.items = rows
            doc.flags.ignore_permissions = True
            doc.save(ignore_permissions=True)
    frappe.db.commit()


_setup_before_normalize = setup


def setup():
    _setup_before_normalize()
    try:
        _normalize_quotation_descriptions()
    except Exception as e:
        frappe.db.rollback()
        print("quotation normalize skipped", e)


def _seed_particular_items():
    group = frappe.db.get_value("Item", {"item_group": ["is", "set"]}, "item_group") or "Services"
    uom = frappe.db.get_value("Item", {}, "stock_uom") or "Nos"
    names = []
    for section, rows in _RELIEF_SECTIONS:
        names.append((section, section, ""))
        for particular, size, qty, days in rows:
            names.append((particular, section, size))
    for item_name, section, size in names:
        try:
            if not frappe.db.exists("Item", item_name):
                frappe.get_doc({"doctype": "Item", "item_code": item_name, "item_name": item_name, "item_group": group, "stock_uom": uom, "is_stock_item": 0, "is_sales_item": 1, "description": section + ((" | " + size) if size else "")}).insert(ignore_permissions=True)
            frappe.db.commit()
        except Exception as e:
            frappe.db.rollback()
            print("item seed skipped", item_name, e)


_setup_before_seed = setup


def setup():
    _setup_before_seed()
    _seed_particular_items()


# --- Expand section-description rows into actual Quotation Item rows ---
_RELIEF_ITEMS_LOOP = """{% set ns = namespace(n=0, section='') %}
{% for row in doc.items %}{% if 'Complete Event Package' not in (row.item_name or '') %}
{% if '|' in (row.description or '') %}<tr class="section"><td colspan="5">{{ row.item_name or row.item_code }}</td></tr>
{% for line in (row.description or '').split('\n') %}{% if '|' in line %}{% set parts = line.split('|') %}{% set ns.n = ns.n + 1 %}<tr><td class="c">{{ ns.n }}</td><td>{{ parts[0] }}</td><td class="c">{{ parts[1] if parts|length > 1 else '' }}</td><td class="c">{{ parts[2] if parts|length > 2 else '' }}</td><td class="c">{{ parts[3] if parts|length > 3 else '' }}</td></tr>{% endif %}{% endfor %}
{% else %}{% if (row.get('relief_section') or '') != ns.section %}{% set ns.section = row.get('relief_section') or '' %}{% if ns.section %}<tr class="section"><td colspan="5">{{ ns.section }}</td></tr>{% endif %}{% endif %}{% set ns.n = ns.n + 1 %}<tr><td class="c">{{ ns.n }}</td><td>{{ row.item_name or row.item_code }}</td><td class="c">{{ row.get('relief_size') or '' }}</td><td class="c">{% if '[qty-blank]' not in (row.description or '') %}{{ row.qty|int if row.qty == row.qty|int else row.qty }}{% endif %}</td><td class="c">{{ row.get('relief_days') or '' }}</td></tr>{% endif %}{% endif %}{% endfor %}
</table>"""

def _relief_print_from_rows():
    import re
    global _RELIEF_QUOTATION_HTML
    new_html, count = re.subn(r"\{% set ns = namespace\(n=0\) %\}.*?</table>", lambda m: _RELIEF_ITEMS_LOOP, _RELIEF_QUOTATION_HTML, flags=re.S)
    if count:
        _RELIEF_QUOTATION_HTML = new_html
    _ensure_relief_quotation_print_format()

def _ensure_item_exists(name, section, size):
    if frappe.db.exists("Item", name):
        return
    group = "Event Functions" if frappe.db.exists("Item Group", "Event Functions") else (frappe.db.get_value("Item", {"item_group": ["is", "set"]}, "item_group") or "Services")
    frappe.get_doc({"doctype": "Item", "item_code": name, "item_name": name, "item_group": group, "stock_uom": "Nos", "is_stock_item": 0, "is_sales_item": 1, "description": (section + (" | " + size if size else ""))}).insert(ignore_permissions=True)

def _expand_quotation_item_rows():
    for qname in frappe.get_all("Quotation", filters={"docstatus": ["<", 2]}, pluck="name"):
        try:
            doc = frappe.get_doc("Quotation", qname)
            if not any("|" in (r.description or "") for r in doc.items):
                continue
            rows = []
            for r in doc.items:
                if "Complete Event Package" in (r.item_name or ""):
                    continue
                if "|" not in (r.description or ""):
                    rows.append(r.as_dict())
                    continue
                section = r.get("relief_section") or r.item_name or r.item_code or ""
                for line in (r.description or "").replace(";", "\n").splitlines():
                    if "|" not in line:
                        continue
                    parts = [p.strip() for p in line.split("|")]
                    while len(parts) < 4:
                        parts.append("")
                    particular, size, qty_text, days = parts[:4]
                    if not particular:
                        continue
                    _ensure_item_exists(particular, section, size)
                    try:
                        qty = float(qty_text)
                    except Exception:
                        qty = 0
                    rows.append({"doctype": "Quotation Item", "item_code": particular, "item_name": particular, "description": particular + ("\n[qty-blank]" if not qty else ""), "qty": qty or 1, "rate": 0, "uom": "Nos", "relief_section": section, "relief_size": size, "relief_days": days})
            if rows:
                doc.items = []
                for row in rows:
                    row.pop("name", None); row.pop("parent", None); row.pop("parenttype", None); row.pop("parentfield", None)
                    doc.append("items", row)
                doc.flags.ignore_permissions = True
                doc.save(ignore_permissions=True)
                frappe.db.commit()
                print("quotation rows expanded", qname, len(rows))
        except Exception as e:
            frappe.db.rollback()
            print("quotation row expansion skipped", qname, e)

def _quotation_grid_labels():
    try:
        if not frappe.db.exists("Property Setter", {"doc_type": "Quotation Item", "field_name": "item_code", "property": "label"}):
            frappe.get_doc({"doctype": "Property Setter", "doc_type": "Quotation Item", "field_name": "item_code", "property": "label", "property_type": "Data", "value": "Particular"}).insert(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        frappe.db.rollback()
        print("quotation grid label skipped", e)

_setup_before_expand = setup
def setup():
    _setup_before_expand()
    _relief_print_from_rows()
    _expand_quotation_item_rows()
    _quotation_grid_labels()


# v2: strip HTML tags stored in section descriptions before creating Items
def _clean_part(text):
    import re as _re
    return _re.sub(r"<[^>]+>", " ", text or "").replace("&amp;", "&").replace("&nbsp;", " ").strip()

def _expand_quotation_item_rows():
    for qname in frappe.get_all("Quotation", filters={"docstatus": ["<", 2]}, pluck="name"):
        try:
            doc = frappe.get_doc("Quotation", qname)
            if not any("|" in (r.description or "") for r in doc.items):
                continue
            rows = []
            for r in doc.items:
                if "Complete Event Package" in (r.item_name or ""):
                    continue
                if "|" not in (r.description or ""):
                    rows.append(r.as_dict())
                    continue
                section = _clean_part(r.get("relief_section") or r.item_name or r.item_code or "")
                for line in (r.description or "").replace(";", "\n").splitlines():
                    if "|" not in line:
                        continue
                    parts = [_clean_part(p) for p in line.split("|")]
                    while len(parts) < 4:
                        parts.append("")
                    particular, size, qty_text, days = parts[:4]
                    if not particular:
                        continue
                    _ensure_item_exists(particular, section, size)
                    try:
                        qty = float(qty_text)
                    except Exception:
                        qty = 0
                    rows.append({"doctype": "Quotation Item", "item_code": particular, "item_name": particular, "description": particular + ("\n[qty-blank]" if not qty else ""), "qty": qty or 1, "rate": 0, "uom": "Nos", "relief_section": section, "relief_size": size, "relief_days": days})
            if rows:
                doc.items = []
                for row in rows:
                    for k in ("name", "parent", "parenttype", "parentfield"):
                        row.pop(k, None)
                    doc.append("items", row)
                doc.flags.ignore_permissions = True
                doc.save(ignore_permissions=True)
                frappe.db.commit()
                print("quotation rows expanded", qname, len(rows))
        except Exception as e:
            frappe.db.rollback()
            print("quotation row expansion skipped", qname, e)

def _quotation_grid_labels():
    pass


# --- Section autocomplete: used sections + standard, default = previous row ---
_RELIEF_STANDARD_SECTIONS = ["Essential", "Carnival & Haldi", "Sangeet", "Ritual", "Varmaala", "Wedding", "Reception", "Essential (Both Days)", "Carnival & Haldi (Day 1)", "Sangeet (Day 1)", "Ritual (Day 2)", "Varmaala (Day 2)", "Wedding (Day 2)"]

def _section_autocomplete():
    name = frappe.db.get_value("Custom Field", {"dt": "Quotation Item", "fieldname": "relief_section"}, "name")
    if name:
        frappe.db.set_value("Custom Field", name, {"fieldtype": "Autocomplete", "options": "\n".join(_RELIEF_STANDARD_SECTIONS)})
    script = """
function relief_section_options(frm) {
    var standard = ['Essential','Carnival & Haldi','Sangeet','Ritual','Varmaala','Wedding','Reception','Essential (Both Days)','Carnival & Haldi (Day 1)','Sangeet (Day 1)','Ritual (Day 2)','Varmaala (Day 2)','Wedding (Day 2)'];
    var used = (frm.doc.items || []).map(function(r) { return r.relief_section; }).filter(Boolean);
    var all = [];
    used.concat(standard).forEach(function(s) { if (all.indexOf(s) === -1) all.push(s); });
    var df = frappe.meta.get_docfield('Quotation Item', 'relief_section');
    if (df) df.options = all.join('\\n');
}
frappe.ui.form.on('Quotation', {
    refresh: function(frm) { relief_section_options(frm); },
    items_add: function(frm, cdt, cdn) {
        var rows = frm.doc.items || [];
        var idx = rows.findIndex(function(r) { return r.name === cdn; });
        var prev = idx > 0 ? rows[idx - 1] : rows[rows.length - 2];
        var row = locals[cdt][cdn];
        if (prev && prev.relief_section && !row.relief_section) {
            row.relief_section = prev.relief_section;
            frm.refresh_field('items');
        }
        relief_section_options(frm);
    }
});
frappe.ui.form.on('Quotation Item', {
    relief_section: function(frm) { relief_section_options(frm); }
});
"""
    if frappe.db.exists("Client Script", "Relief Quotation Section Autocomplete"):
        cs = frappe.get_doc("Client Script", "Relief Quotation Section Autocomplete")
    else:
        cs = frappe.get_doc({"doctype": "Client Script", "name": "Relief Quotation Section Autocomplete"})
    cs.dt = "Quotation"; cs.view = "Form"; cs.enabled = 1; cs.script = script
    cs.flags.ignore_permissions = True
    cs.save(ignore_permissions=True)
    frappe.clear_cache()
    frappe.db.commit()

_setup_before_section_ac = setup
def setup():
    _setup_before_section_ac()
    try:
        _section_autocomplete()
    except Exception as e:
        frappe.db.rollback()
        print("section autocomplete skipped", e)


# --- Never rebuild quotation items on migrate; restore Nikunj exact rows once ---
def _ensure_quotation_fields_and_data():
    for qname in ("SAL-QTN-2026-00001", "SAL-QTN-2026-00002"):
        if not frappe.db.exists("Quotation", qname):
            continue
        doc = frappe.get_doc("Quotation", qname)
        changed = False
        for field, value in (("relief_venue", "Praveg Resort, Kachigam"), ("relief_client_phone", "9820113581"), ("relief_event_date", "2027-01-27"), ("relief_event_end_date", "2027-01-28")):
            if doc.meta.has_field(field) and not doc.get(field):
                doc.set(field, value); changed = True
        if changed:
            doc.flags.ignore_permissions = True
            doc.save(ignore_permissions=True)
    frappe.db.commit()

_NIKUNJ_EXACT = [
("Essential (Both Days)", ["3D Welcome Setup|4*8FT|7|2","Welcome Signboard|3*6|1|2","Main Entrance Gate|12*12|1|2","Hospitality Desk|10*3|1|2","LED Par Light||30|2","Ganesh Idol Decor||1|2"]),
("Carnival & Haldi (Day 1)", ["Function Signboard|3*5|3|1","Gate Walkway|12*20|1|1","Couple Seating (Haldi)|12*16|1|1","Carpet (Haldi)|10*10|1|1","Couple Sofa Gardening||1|1","Urli||2|1","Indian Seatings||6|1","Shade Drapes|50*20|2|1","Game Shade|40*40|1|1","Photobooth|10*10|1|1","Chairs with Bow||200|1","Genda Flowers||1|1","Ambience on Stairs Decor (Rajwadi)|||1","Genset without Diesel|62KV|1|1"]),
("Sangeet (Day 1)", ["Mirror Welcome|3*6|1|1","Gate Walkway|8*140|1|1","Sangeet Setup Stage (Truss)|20*32|1|1","DJ Console||5|1","Couple Sofa Gardening||1|1","Photobooth|10*10|1|1","Candles||50|1","Mattresses||80|1","Round Tables||10|1","Dunlop Sofas||12|1","LED Par Lights||60|1","Ground Lights||40|1","Genset without Diesel|125KV|1|1"]),
("Ritual (Day 2)", ["Stage (Groom)|10*10|2|1","Flex Backdrop (Bride)|10*10|1|1","Indian Seating||2|1","Chairs||150|1","Bajot Patla||4|1","Shade|30*40|1|1","Gazebo||4|1","Coolers||8|1","Tables with Frill||5|1","Genset without Diesel|62KV|1|1"]),
("Varmaala (Day 2)", ["Platform|10*10|1|1","Mirror Walkway|4*20|1|1","Garlands||2|1","Floral Chaddar||1|1"]),
("Wedding (Day 2)", ["Gate Walkway|8*120|1|1","Phera Mandap|24*24|1|1","Chandeliers|16*16|1|1","Seating Sofas (VIP)||10|1","Mattresses||100|1","Chairs||300|1","Round Tables||20|1","Dining Tables||50|1","Dining Chairs||400|1","Coolers||15|1","Buffet Setup||1|1","Golden Props Ambience|||1","Welcome Signboard|3*6|2|1","Photobooth|10*10|1|1","LED Par Lights||40|1","Ground Lights||70|1","Genset without Diesel|125KV|1|1"]),
]

def _restore_nikunj_exact():
    for qname in ("SAL-QTN-2026-00001", "SAL-QTN-2026-00002"):
        if not frappe.db.exists("Quotation", qname):
            continue
        doc = frappe.get_doc("Quotation", qname)
        names = [r.item_name for r in doc.items]
        if "3D Welcome Setup" in names:
            continue
        if "3D Welcome" not in names:
            continue
        doc.items = []
        for section, lines in _NIKUNJ_EXACT:
            for line in lines:
                particular, size, qty_text, days = line.split("|")
                _ensure_item_exists(particular, section, size)
                qty = float(qty_text) if qty_text else 0
                doc.append("items", {"doctype": "Quotation Item", "item_code": particular, "item_name": particular, "description": particular + ("\n[qty-blank]" if not qty else ""), "qty": qty or 1, "rate": 0, "uom": "Nos", "relief_section": section, "relief_size": size, "relief_days": days})
        doc.flags.ignore_permissions = True
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("nikunj exact rows restored", qname, len(doc.items))

_setup_before_restore = setup
def setup():
    _setup_before_restore()
    try:
        _restore_nikunj_exact()
    except Exception as e:
        frappe.db.rollback()
        print("nikunj restore skipped", e)


_NIKUNJ_EXACT = [
("Essential (Both Days)", ["3D Welcome Setup|4*8FT|7|2","Welcome Signboard|3*6|1|2","Main Entrance Gate|12*12|1|2","Hospitality Desk|10*3|1|2","LED Par Light||30|2","Ganesh Idol Decor||1|2"]),
("Carnival & Haldi (Day 1)", ["Function Signboard|3*5|3|1","Gate with Walkway|12*20|1|1","Couple Seating with Backdrop|12*16|1|1","Carpet on Edge with Backdrop (Haldi)|10*10|1|1","Couple Sofa||1|1","Urli||2|1","Indian Seatings||6|1","Shade with Drapes|50*20|2|1","Shade for Game Area|40*40|1|1","Photobooth|10*10|1|1","Chairs with Bow||200|1","Genda Petals|10KG|1|1","Ambience on Stairs Decor (Rajwadi)|||1","Genset without Diesel|62KV|1|1"]),
("Sangeet (Day 1)", ["Mirror Signboard with Floral|3*6|1|1","Gate with Walkway|8*140|1|1","Main Stage with Backdrop|20*32|1|1","Console Table with Candles and Floral||5|1","Couple Sofa Gardening||1|1","Photobooth Gate Area|10*10|1|1","Candle Ambience||50|1","Mattresses with Cover and Pillow||80|1","Round Table with Overlay||10|1","Dunlop Sofa for Guest||12|1","LED Par Light||60|1","Ground Lights||40|1","Genset without Diesel|125KV|1|1"]),
("Ritual (Day 2)", ["Stage with Backdrop Groom|10*10|2|1","Flex Backdrop for Bride|10*10|1|1","Indian Seating Bride and Groom||2|1","Chairs with Bow||150|1","2 Bajot 2 Patla||4|1","Shade|30*40|1|1","Gazebo Colourful Drape||4|1","Jumbo Coolers||8|1","Table with Frill||5|1","Genset|62KV|1|1"]),
("Varmaala (Day 2)", ["Stage Platform with Carpet|10*10|1|1","Mirror Walkway|4*20|1|1","Couple Garland||2|1","Floral Chaddar Bride Entry||1|1"]),
("Wedding (Day 2)", ["Gate with Walkway|8*120|1|1","Phera Platform 1ft|24*24|1|1","Chandeliers and Flower Hangings on Tree|16*16|1|1","Tree Trunk Drape Red Cloth||1|1","Photobooth|10*10|1|1","Couples Chairs Low||6|1","Gazebo|12*12|3|1","Gazebo with Dunlop Sofa||9|1","Chauri||4|1","Golden Props Ambience|||1","2 Bajot 2 Patla 1 Hawan Kund||5|1","Dunlop Mattresses with Cover||10|1","Dunlop Sofa||12|1","Chairs with Bow||200|1","Round Table with Overlay||10|1","LED Par Lights||40|1","Ground Lights||70|1","Genset|125KV|1|1"]),
]


# v2: insert new Client Script instead of save
def _section_autocomplete_v2():
    name = frappe.db.get_value("Custom Field", {"dt": "Quotation Item", "fieldname": "relief_section"}, "name")
    if name:
        frappe.db.set_value("Custom Field", name, {"fieldtype": "Autocomplete", "options": "\n".join(_RELIEF_STANDARD_SECTIONS)})
        frappe.db.commit()
    script = """
function relief_section_options(frm) {
    var standard = ['Essential','Carnival & Haldi','Sangeet','Ritual','Varmaala','Wedding','Reception','Essential (Both Days)','Carnival & Haldi (Day 1)','Sangeet (Day 1)','Ritual (Day 2)','Varmaala (Day 2)','Wedding (Day 2)'];
    var used = (frm.doc.items || []).map(function(r) { return r.relief_section; }).filter(Boolean);
    var all = [];
    used.concat(standard).forEach(function(s) { if (all.indexOf(s) === -1) all.push(s); });
    var df = frappe.meta.get_docfield('Quotation Item', 'relief_section');
    if (df) df.options = all.join('\\n');
}
frappe.ui.form.on('Quotation', {
    refresh: function(frm) { relief_section_options(frm); },
    items_add: function(frm, cdt, cdn) {
        var rows = frm.doc.items || [];
        var idx = rows.findIndex(function(r) { return r.name === cdn; });
        var prev = idx > 0 ? rows[idx - 1] : rows[rows.length - 2];
        var row = locals[cdt][cdn];
        if (prev && prev.relief_section && !row.relief_section) {
            frappe.model.set_value(cdt, cdn, 'relief_section', prev.relief_section);
        }
        relief_section_options(frm);
    }
});
frappe.ui.form.on('Quotation Item', {
    relief_section: function(frm) { relief_section_options(frm); }
});
"""
    if frappe.db.exists("Client Script", "Relief Quotation Section Autocomplete"):
        cs = frappe.get_doc("Client Script", "Relief Quotation Section Autocomplete")
        cs.dt = "Quotation"; cs.view = "Form"; cs.enabled = 1; cs.script = script
        cs.flags.ignore_permissions = True
        cs.save(ignore_permissions=True)
    else:
        frappe.get_doc({"doctype": "Client Script", "name": "Relief Quotation Section Autocomplete", "dt": "Quotation", "view": "Form", "enabled": 1, "script": script}).insert(ignore_permissions=True)
    frappe.clear_cache()
    frappe.db.commit()

_setup_before_section_v2 = setup
def setup():
    _setup_before_section_v2()
    try:
        _section_autocomplete_v2()
    except Exception as e:
        frappe.db.rollback()
        print("section autocomplete v2 skipped", e)


# v3: default section via grid add_new_row wrap
def _section_default_v3():
    script = """
function relief_section_options(frm) {
    var standard = ['Essential','Carnival & Haldi','Sangeet','Ritual','Varmaala','Wedding','Reception','Essential (Both Days)','Carnival & Haldi (Day 1)','Sangeet (Day 1)','Ritual (Day 2)','Varmaala (Day 2)','Wedding (Day 2)'];
    var used = (frm.doc.items || []).map(function(r) { return r.relief_section; }).filter(Boolean);
    var all = [];
    used.concat(standard).forEach(function(s) { if (all.indexOf(s) === -1) all.push(s); });
    var df = frappe.meta.get_docfield('Quotation Item', 'relief_section');
    if (df) df.options = all.join('\\n');
}
function relief_default_section(frm, row) {
    var rows = frm.doc.items || [];
    var idx = row ? rows.findIndex(function(r) { return r.name === row.name; }) : rows.length - 1;
    var prev = idx > 0 ? rows[idx - 1] : null;
    var target = row || rows[idx];
    if (target && prev && prev.relief_section && !target.relief_section) {
        frappe.model.set_value(target.doctype, target.name, 'relief_section', prev.relief_section);
    }
}
frappe.ui.form.on('Quotation', {
    refresh: function(frm) {
        relief_section_options(frm);
        var grid = frm.fields_dict.items && frm.fields_dict.items.grid;
        if (grid && grid.add_new_row && !grid._relief_section_default) {
            grid._relief_section_default = true;
            var orig = grid.add_new_row.bind(grid);
            grid.add_new_row = function() {
                var row = orig.apply(null, arguments);
                setTimeout(function() { relief_default_section(frm, row); }, 50);
                return row;
            };
        }
    },
    items_add: function(frm, cdt, cdn) { relief_default_section(frm, locals[cdt][cdn]); relief_section_options(frm); }
});
frappe.ui.form.on('Quotation Item', {
    items_add: function(frm, cdt, cdn) { relief_default_section(frm, locals[cdt][cdn]); },
    relief_section: function(frm) { relief_section_options(frm); }
});
"""
    cs = frappe.get_doc("Client Script", "Relief Quotation Section Autocomplete")
    cs.script = script; cs.enabled = 1
    cs.flags.ignore_permissions = True
    cs.save(ignore_permissions=True)
    frappe.clear_cache()
    frappe.db.commit()

_setup_before_section_v3 = setup
def setup():
    _setup_before_section_v3()
    try:
        _section_default_v3()
    except Exception as e:
        frappe.db.rollback()
        print("section default v3 skipped", e)


# --- Print strictly by relief_section, never parse description ---
_RELIEF_ITEMS_LOOP = """{% set ns = namespace(n=0, section='__none__') %}
{% for row in doc.items %}{% if 'Complete Event Package' not in (row.item_name or '') %}{% if (row.get('relief_section') or '') != ns.section %}{% set ns.section = row.get('relief_section') or '' %}{% if ns.section %}<tr class="section"><td colspan="5">{{ ns.section }}</td></tr>{% endif %}{% endif %}{% set ns.n = ns.n + 1 %}<tr><td class="c">{{ ns.n }}</td><td>{{ row.item_name or row.item_code }}</td><td class="c">{{ row.get('relief_size') or '' }}</td><td class="c">{% if '[qty-blank]' not in (row.description or '') %}{{ row.qty|int if row.qty == row.qty|int else row.qty }}{% endif %}</td><td class="c">{{ row.get('relief_days') or '' }}</td></tr>{% endif %}{% endfor %}
</tbody></table>"""

def _clean_row_descriptions():
    for row in frappe.get_all("Quotation Item", filters={"description": ["like", "%|%"]}, fields=["name", "item_name", "relief_section", "description"]):
        if row.relief_section and row.item_name and row.item_name != row.relief_section:
            frappe.db.set_value("Quotation Item", row.name, "description", row.item_name, update_modified=False)
    frappe.db.commit()

_setup_before_strict_print = setup
def setup():
    _setup_before_strict_print()
    try:
        _relief_print_from_rows()
        _clean_row_descriptions()
    except Exception as e:
        frappe.db.rollback()
        print("strict print skipped", e)


# Only multi-line pipe descriptions are section rows
_expand_before_guard = _expand_quotation_item_rows
def _expand_quotation_item_rows():
    for qname in frappe.get_all("Quotation", filters={"docstatus": ["<", 2]}, pluck="name"):
        doc = frappe.get_doc("Quotation", qname)
        section_rows = [r for r in doc.items if (r.description or "").count("|") >= 3]
        if not section_rows:
            continue
        _expand_before_guard()
        break


def _force_strict_print():
    import re
    pf = frappe.get_doc("Print Format", "Relief Quotation")
    new_html, count = re.subn(r"\{% set ns = namespace\(n=0[^%]*%\) %\}.*?</table>", lambda m: _RELIEF_ITEMS_LOOP, pf.html or "", flags=re.S)
    if not count:
        new_html, count = re.subn(r"\{% set ns = namespace\(n=0[^%]*%\}.*?</table>", lambda m: _RELIEF_ITEMS_LOOP, pf.html or "", flags=re.S)
    print("force strict print replacements", count)
    if count:
        frappe.db.set_value("Print Format", "Relief Quotation", "html", new_html)
        frappe.clear_cache()
        frappe.db.commit()

_setup_before_force_strict = setup
def setup():
    _setup_before_force_strict()
    try:
        _force_strict_print()
        _clean_row_descriptions()
    except Exception as e:
        frappe.db.rollback()
        print("force strict print skipped", e)


_setup_before_force_v4 = setup
def setup():
    try:
        _setup_before_force_v4()
    except Exception as e:
        frappe.db.rollback()
        print("setup chain error before force strict:", e)
    try:
        _force_strict_print()
        _clean_row_descriptions()
    except Exception as e:
        frappe.db.rollback()
        print("force strict v4 skipped", e)


# --- Revisions as sub-versions of a parent quotation ---
@frappe.whitelist()
def create_revision(name):
    src = frappe.get_doc("Quotation", name)
    parent = src.get("relief_parent_quotation") or src.name
    count = frappe.db.count("Quotation", {"relief_parent_quotation": parent})
    doc = frappe.copy_doc(src)
    doc.relief_parent_quotation = parent
    doc.relief_is_revision = 1
    doc.relief_revision = count + 1
    doc.relief_revision_count = 0
    doc.docstatus = 0
    doc.flags.ignore_permissions = True
    doc.insert(ignore_permissions=True)
    frappe.db.set_value("Quotation", parent, "relief_revision_count", count + 1, update_modified=False)
    frappe.db.commit()
    return doc.name

def _revision_subversions():
    create_custom_fields({"Quotation": [
        {"fieldname": "relief_parent_quotation", "label": "Parent Quotation", "fieldtype": "Link", "options": "Quotation", "insert_after": "relief_revision", "in_list_view": 1},
        {"fieldname": "relief_is_revision", "label": "Is Revision", "fieldtype": "Check", "insert_after": "relief_parent_quotation"},
        {"fieldname": "relief_revision_count", "label": "Revisions", "fieldtype": "Int", "insert_after": "relief_is_revision", "read_only": 1, "in_list_view": 1},
    ]}, ignore_validate=True)
    frappe.clear_cache(doctype="Quotation")
    if frappe.db.exists("Quotation", "SAL-QTN-2026-00002") and frappe.db.exists("Quotation", "SAL-QTN-2026-00001"):
        frappe.db.set_value("Quotation", "SAL-QTN-2026-00002", {"relief_parent_quotation": "SAL-QTN-2026-00001", "relief_is_revision": 1, "relief_revision": 1}, update_modified=False)
    for q in frappe.get_all("Quotation", filters={"relief_is_revision": ["!=", 1]}, pluck="name"):
        frappe.db.set_value("Quotation", q, "relief_revision_count", frappe.db.count("Quotation", {"relief_parent_quotation": q}), update_modified=False)
    form_script = """
frappe.ui.form.on('Quotation', { refresh: function(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button('Create Revision', function() { frappe.call({method: 'relief_events.wedding_setup.create_revision', args: {name: frm.doc.name}, callback: function(r) { frappe.set_route('Form', 'Quotation', r.message); }}); });
    frm.add_custom_button('Generate 60-30-10 Instalments', function() { frappe.call({method: 'relief_events.wedding_setup.make_instalments', args: {name: frm.doc.name}, callback: function() { frappe.msgprint('Instalments generated'); }}); });
    if (frm.doc.relief_is_revision && frm.doc.relief_parent_quotation) {
        frm.add_custom_button('Main Quotation', function() { frappe.set_route('Form', 'Quotation', frm.doc.relief_parent_quotation); });
        frm.dashboard.add_comment('Revision Rev ' + (frm.doc.relief_revision || 1) + ' of ' + frm.doc.relief_parent_quotation, 'blue', true);
    } else if (frm.doc.relief_revision_count) {
        frm.add_custom_button('Revisions (' + frm.doc.relief_revision_count + ')', function() { frappe.route_options = {relief_parent_quotation: frm.doc.name}; frappe.set_route('List', 'Quotation'); });
    }
}});
"""
    if frappe.db.exists("Client Script", "Relief Quotation Revision"):
        cs = frappe.get_doc("Client Script", "Relief Quotation Revision"); cs.script = form_script; cs.enabled = 1; cs.flags.ignore_permissions = True; cs.save(ignore_permissions=True)
    else:
        frappe.get_doc({"doctype": "Client Script", "name": "Relief Quotation Revision", "dt": "Quotation", "view": "Form", "enabled": 1, "script": form_script}).insert(ignore_permissions=True)
    list_script = """
frappe.listview_settings['Quotation'] = Object.assign(frappe.listview_settings['Quotation'] || {}, {
    add_fields: ['relief_revision_count', 'relief_parent_quotation', 'relief_is_revision', 'relief_revision'],
    onload: function(listview) {
        var opts = frappe.route_options || {};
        if (!opts.relief_parent_quotation && !listview._relief_show_revisions) {
            listview.filter_area.add('Quotation', 'relief_is_revision', '!=', 1);
        }
        listview.page.add_inner_button(__('Show Revisions'), function() {
            listview._relief_show_revisions = true;
            listview.filter_area.remove('relief_is_revision');
            listview.refresh();
        });
        listview.page.add_inner_button(__('Main Quotations Only'), function() {
            listview._relief_show_revisions = false;
            listview.filter_area.add('Quotation', 'relief_is_revision', '!=', 1);
            listview.refresh();
        });
    }
});
"""
    if frappe.db.exists("Client Script", "Relief Quotation List Revisions"):
        cs = frappe.get_doc("Client Script", "Relief Quotation List Revisions"); cs.script = list_script; cs.enabled = 1; cs.flags.ignore_permissions = True; cs.save(ignore_permissions=True)
    else:
        frappe.get_doc({"doctype": "Client Script", "name": "Relief Quotation List Revisions", "dt": "Quotation", "view": "List", "enabled": 1, "script": list_script}).insert(ignore_permissions=True)
    import re
    pf = frappe.get_doc("Print Format", "Relief Quotation")
    if "relief_is_revision" not in (pf.html or ""):
        row = "<tr><td><b>Revision:</b></td><td>{% if doc.get('relief_is_revision') %}Rev {{ doc.relief_revision or 1 }} of {{ doc.relief_parent_quotation or '' }}{% else %}Main{% if doc.get('relief_revision_count') %} ({{ doc.relief_revision_count }} revision(s)){% endif %}{% endif %}</td><td></td><td></td></tr>"
        new_html, count = re.subn(r"(Event:</b>.*?</tr>)", lambda m: m.group(1) + row, pf.html or "", count=1, flags=re.S)
        if count:
            frappe.db.set_value("Print Format", "Relief Quotation", "html", new_html)
    frappe.clear_cache()
    frappe.db.commit()

_setup_before_revisions = setup
def setup():
    try:
        _setup_before_revisions()
    except Exception as e:
        frappe.db.rollback()
        print("setup chain error before revisions:", e)
    try:
        _revision_subversions()
        _force_strict_print()
    except Exception as e:
        frappe.db.rollback()
        print("revision subversions skipped", e)


def _print_revision_line():
    import re
    pf = frappe.get_doc("Print Format", "Relief Quotation")
    if "relief_is_revision" in (pf.html or ""):
        return
    row = "<tr><td class=\"lbl\">Revision:</td><td colspan=\"3\">{% if doc.get('relief_is_revision') %}Rev {{ doc.relief_revision or 1 }} of {{ doc.relief_parent_quotation or '' }}{% else %}Main{% if doc.get('relief_revision_count') %} ({{ doc.relief_revision_count }} revision(s)){% endif %}{% endif %}</td></tr>"
    new_html, count = re.subn(r"(Event:</td>.*?</tr>)", lambda m: m.group(1) + row, pf.html or "", count=1, flags=re.S)
    print("print revision line", count)
    if count:
        frappe.db.set_value("Print Format", "Relief Quotation", "html", new_html)
        frappe.clear_cache()
        frappe.db.commit()

_setup_before_print_revision = setup
def setup():
    try:
        _setup_before_print_revision()
    except Exception as e:
        frappe.db.rollback()
        print("setup chain error before print revision:", e)
    try:
        _print_revision_line()
        _force_strict_print()
    except Exception as e:
        frappe.db.rollback()
        print("print revision line skipped", e)


def _link_legacy_revisions():
    for row in frappe.get_all("Quotation", filters={"relief_revision": [">", 0], "relief_is_revision": ["!=", 1]}, fields=["name", "party_name"], order_by="creation asc"):
        parent = frappe.db.get_value("Quotation", {"party_name": row.party_name, "relief_is_revision": ["!=", 1], "name": ["!=", row.name]}, "name", order_by="creation asc")
        if parent:
            frappe.db.set_value("Quotation", row.name, {"relief_parent_quotation": parent, "relief_is_revision": 1, "relief_revision": frappe.db.count("Quotation", {"relief_parent_quotation": parent}) + 1}, update_modified=False)
    for q in frappe.get_all("Quotation", filters={"relief_is_revision": ["!=", 1]}, pluck="name"):
        frappe.db.set_value("Quotation", q, "relief_revision_count", frappe.db.count("Quotation", {"relief_parent_quotation": q}), update_modified=False)
    frappe.db.commit()

_setup_before_legacy_revisions = setup
def setup():
    try:
        _setup_before_legacy_revisions()
    except Exception as e:
        frappe.db.rollback()
        print("setup chain error before legacy revisions:", e)
    try:
        _link_legacy_revisions()
    except Exception as e:
        frappe.db.rollback()
        print("legacy revisions skipped", e)


# --- Opening main quotation shows latest revision only ---
def _latest_revision_script():
    script = """
frappe.ui.form.on('Quotation', { refresh: function(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button('Create Revision', function() { frappe.call({method: 'relief_events.wedding_setup.create_revision', args: {name: frm.doc.name}, callback: function(r) { frappe.set_route('Form', 'Quotation', r.message); }}); });
    frm.add_custom_button('Generate 60-30-10 Instalments', function() { frappe.call({method: 'relief_events.wedding_setup.make_instalments', args: {name: frm.doc.name}, callback: function() { frappe.msgprint('Instalments generated'); }}); });
    if (frm.doc.relief_is_revision && frm.doc.relief_parent_quotation) {
        frm.add_custom_button('View Main', function() { sessionStorage.setItem('relief_view_main_' + frm.doc.relief_parent_quotation, '1'); frappe.set_route('Form', 'Quotation', frm.doc.relief_parent_quotation); });
        frm.add_custom_button('Older Revisions', function() { frappe.route_options = {relief_parent_quotation: frm.doc.relief_parent_quotation}; frappe.set_route('List', 'Quotation'); });
        frappe.db.get_value('Quotation', frm.doc.relief_parent_quotation, 'relief_revision_count').then(function(r) {
            var count = (r.message && r.message.relief_revision_count) || 0;
            var latest = count && (frm.doc.relief_revision || 0) >= count;
            frm.dashboard.add_comment(latest ? ('Rev ' + frm.doc.relief_revision + ' — latest revision of ' + frm.doc.relief_parent_quotation) : ('Revision Rev ' + (frm.doc.relief_revision || 1) + ' of ' + frm.doc.relief_parent_quotation), latest ? 'green' : 'blue', true);
        });
    } else if (frm.doc.relief_revision_count) {
        frm.add_custom_button('Revisions (' + frm.doc.relief_revision_count + ')', function() { frappe.route_options = {relief_parent_quotation: frm.doc.name}; frappe.set_route('List', 'Quotation'); });
        var key = 'relief_view_main_' + frm.doc.name;
        if (sessionStorage.getItem(key)) {
            sessionStorage.removeItem(key);
            frm.dashboard.add_comment('Viewing main quotation — latest revision is Rev ' + frm.doc.relief_revision_count, 'orange', true);
            frm.add_custom_button('Latest Revision', function() { frappe.db.get_list('Quotation', {filters: {relief_parent_quotation: frm.doc.name}, fields: ['name'], order_by: 'relief_revision desc', limit: 1}).then(function(rows) { if (rows && rows.length) frappe.set_route('Form', 'Quotation', rows[0].name); }); });
        } else if (!frm._relief_redirecting_latest) {
            frm._relief_redirecting_latest = true;
            frappe.db.get_list('Quotation', {filters: {relief_parent_quotation: frm.doc.name}, fields: ['name'], order_by: 'relief_revision desc', limit: 1}).then(function(rows) {
                if (rows && rows.length && rows[0].name !== frm.doc.name) frappe.set_route('Form', 'Quotation', rows[0].name);
            });
        }
    }
}});
"""
    cs = frappe.get_doc("Client Script", "Relief Quotation Revision")
    cs.script = script; cs.enabled = 1; cs.flags.ignore_permissions = True
    cs.save(ignore_permissions=True)
    frappe.clear_cache()
    frappe.db.commit()

_setup_before_latest_revision = setup
def setup():
    try:
        _setup_before_latest_revision()
    except Exception as e:
        frappe.db.rollback()
        print("setup chain error before latest revision:", e)
    try:
        _latest_revision_script()
    except Exception as e:
        frappe.db.rollback()
        print("latest revision script skipped", e)


# Rename script to bust browser doctype cache
_setup_before_rename = setup
def setup():
    try:
        _setup_before_rename()
    except Exception as e:
        frappe.db.rollback()
        print('setup chain error before rename:', e)
    try:
        old = frappe.get_doc('Client Script', 'Relief Quotation Revision')
        if frappe.db.exists('Client Script', 'Relief Quotation Latest Revision'):
            cs = frappe.get_doc('Client Script', 'Relief Quotation Latest Revision')
            cs.script = old.script; cs.enabled = 1; cs.dt = 'Quotation'; cs.view = 'Form'
            cs.save(ignore_permissions=True)
        else:
            cs = frappe.get_doc({'doctype': 'Client Script', 'name': 'Relief Quotation Latest Revision', 'dt': 'Quotation', 'view': 'Form', 'enabled': 1, 'script': old.script})
            cs.insert(ignore_permissions=True)
        old.enabled = 0; old.save(ignore_permissions=True)
        frappe.clear_cache()
        frappe.db.commit()
    except Exception as e:
        frappe.db.rollback()
        print('rename revision script skipped', e)


# --- Version column/badge in quotation list ---
def _recompute_version_labels():
    rows = frappe.get_all('Quotation', fields=['name','relief_is_revision','relief_revision','relief_parent_quotation','relief_revision_count'], limit_page_length=0)
    maxrev = {}
    for r in rows:
        if r.relief_parent_quotation:
            maxrev[r.relief_parent_quotation] = max(maxrev.get(r.relief_parent_quotation,0), r.relief_revision or 0)
    for r in rows:
        if r.relief_is_revision:
            label = 'V%s' % (r.relief_revision or 0)
            if (r.relief_revision or 0) >= maxrev.get(r.relief_parent_quotation,0) and (r.relief_revision or 0) > 0:
                label += ' Latest'
        elif (r.relief_revision_count or 0) > 0:
            label = 'Latest V%s' % r.relief_revision_count
        else:
            label = 'Main'
        frappe.db.set_value('Quotation', r.name, 'relief_version_label', label, update_modified=False)

_create_revision_before_version = create_revision
def create_revision(name):
    result = _create_revision_before_version(name)
    try:
        _recompute_version_labels(); frappe.db.commit()
    except Exception as e:
        frappe.db.rollback(); print('version labels after revision skipped', e)
    return result

_VERSION_LIST_JS = '''
frappe.listview_settings['Quotation'] = {
    add_fields: ['relief_is_revision','relief_revision','relief_revision_count','relief_version_label','relief_parent_quotation'],
    formatters: {
        relief_version_label: function(value, df, doc) {
            let v = value || '';
            if (!doc.relief_is_revision && doc.relief_revision_count) v = 'Latest V' + doc.relief_revision_count;
            if (doc.relief_is_revision && doc.relief_revision) v = 'V' + doc.relief_revision + ((value||'').indexOf('Latest') > -1 ? ' Latest' : '');
            if (!v) return '';
            let latest = v.indexOf('Latest') > -1;
            let parts = v.replace('Latest','').trim();
            let html = '<span class="indicator-pill ' + (latest ? 'green' : 'gray') + '">' + frappe.utils.escape_html(parts) + '</span>';
            if (latest) html += ' <span class="indicator-pill green">Latest</span>';
            return html;
        }
    },
    onload: function(listview) {
        const opts = frappe.route_options || {};
        if (opts.relief_parent_quotation) { listview.sort_by = 'relief_revision'; listview.sort_order = 'desc'; }
        listview.page.add_inner_button(__('Show Revisions'), function() {
            listview.filter_area.remove('relief_is_revision');
            listview.sort_by = 'relief_revision'; listview.sort_order = 'desc';
            listview.refresh();
        });
        listview.page.add_inner_button(__('Main Quotations Only'), function() {
            listview.filter_area.add([[listview.doctype, 'relief_is_revision', '!=', 1]]);
            listview.sort_by = 'creation'; listview.sort_order = 'desc';
            listview.refresh();
        });
        if (!opts.relief_parent_quotation) {
            setTimeout(function() {
                const has = listview.filter_area.get().some(f => f[1] === 'relief_is_revision');
                if (!has) { listview.filter_area.add([[listview.doctype, 'relief_is_revision', '!=', 1]]); listview.refresh(); }
            }, 300);
        } else {
            setTimeout(function() { listview.refresh(); }, 300);
        }
    }
};
'''

def _version_badge_setup():
    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
    create_custom_fields({'Quotation': [dict(fieldname='relief_version_label', label='Version', fieldtype='Data', insert_after='relief_parent_quotation', in_list_view=1, read_only=1)]}, ignore_validate=True)
    frappe.db.set_value('Custom Field', 'Quotation-relief_version_label', {'in_list_view':1,'label':'Version','read_only':1}, update_modified=False)
    _recompute_version_labels()
    if frappe.db.exists('Client Script', 'Relief Quotation List Versions'):
        cs = frappe.get_doc('Client Script', 'Relief Quotation List Versions')
        cs.script = _VERSION_LIST_JS; cs.enabled = 1; cs.dt = 'Quotation'; cs.view = 'List'
        cs.save(ignore_permissions=True)
    else:
        cs = frappe.get_doc({'doctype':'Client Script','name':'Relief Quotation List Versions','dt':'Quotation','view':'List','enabled':1,'script':_VERSION_LIST_JS})
        cs.insert(ignore_permissions=True)
    if frappe.db.exists('Client Script', 'Relief Quotation List Revisions'):
        old = frappe.get_doc('Client Script', 'Relief Quotation List Revisions')
        old.enabled = 0; old.save(ignore_permissions=True)
    frappe.clear_cache(); frappe.db.commit()

_setup_before_version = setup
def setup():
    try:
        _setup_before_version()
    except Exception as e:
        frappe.db.rollback(); print('setup chain error before version:', e)
    try:
        _version_badge_setup()
    except Exception as e:
        frappe.db.rollback(); print('version badge setup skipped', e)
create_revision = frappe.whitelist()(create_revision)


# Ensure Version column in saved List View Settings
_setup_before_listcols = setup
def setup():
    try:
        _setup_before_listcols()
    except Exception as e:
        frappe.db.rollback(); print('setup chain error before listcols:', e)
    try:
        import json as _json
        for name in frappe.get_all('List View Settings', filters={'name':'Quotation'}, pluck='name'):
            fields = _json.loads(frappe.db.get_value('List View Settings', name, 'fields') or '[]')
            if not any(f.get('fieldname') == 'relief_version_label' for f in fields):
                idx = next((i+1 for i,f in enumerate(fields) if f.get('fieldname') in ('status_field','status')), 1)
                fields.insert(idx, {'fieldname':'relief_version_label','label':'Version','width':150})
                frappe.db.set_value('List View Settings', name, 'fields', _json.dumps(fields), update_modified=False)
        frappe.clear_cache(); frappe.db.commit()
    except Exception as e:
        frappe.db.rollback(); print('list cols version skipped', e)


# --- Recompute latest/count from actual revisions (delete/trash safe) ---
def _recompute_version_labels(exclude=None):
    rows = frappe.get_all('Quotation', fields=['name','relief_is_revision','relief_revision','relief_parent_quotation','relief_revision_count'], limit_page_length=0)
    rows = [r for r in rows if r.name != exclude]
    maxrev = {}; childcount = {}
    for r in rows:
        if r.relief_parent_quotation:
            maxrev[r.relief_parent_quotation] = max(maxrev.get(r.relief_parent_quotation,0), r.relief_revision or 0)
            childcount[r.relief_parent_quotation] = childcount.get(r.relief_parent_quotation,0) + 1
    for r in rows:
        if r.relief_is_revision:
            label = 'V%s' % (r.relief_revision or 0)
            if (r.relief_revision or 0) >= maxrev.get(r.relief_parent_quotation,0) and (r.relief_revision or 0) > 0:
                label += ' Latest'
            frappe.db.set_value('Quotation', r.name, 'relief_version_label', label, update_modified=False)
        else:
            count = childcount.get(r.name,0); latest = maxrev.get(r.name,0)
            label = ('Latest V%s' % latest) if latest else 'Main'
            frappe.db.set_value('Quotation', r.name, {'relief_version_label': label, 'relief_revision_count': count}, update_modified=False)

def on_quotation_delete(doc, method=None):
    try:
        _recompute_version_labels(exclude=doc.name)
    except Exception as e:
        print('version recompute on delete skipped', e)

_setup_before_deletefix = setup
def setup():
    try:
        _setup_before_deletefix()
    except Exception as e:
        frappe.db.rollback(); print('setup chain error before deletefix:', e)
    try:
        _recompute_version_labels(); frappe.clear_cache(); frappe.db.commit()
    except Exception as e:
        frappe.db.rollback(); print('deletefix recompute skipped', e)
