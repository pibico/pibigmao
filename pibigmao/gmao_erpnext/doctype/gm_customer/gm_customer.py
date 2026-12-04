# Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt


import frappe
import frappe.defaults
from frappe import _, msgprint, qb
from frappe.contacts.address_and_contact import (
	delete_contact_and_address,
	load_address_and_contact,
)
from frappe.model.document import Document
from frappe.model.naming import set_name_by_naming_series, set_name_from_naming_options
from frappe.utils import cint, cstr, get_link_to_form
from frappe.utils.deprecations import deprecated


class GMCustomer(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		account_manager: DF.Link | None
		customer_details: DF.Text | None
		customer_name: DF.Data
		customer_pos_id: DF.Data | None
		customer_primary_address: DF.Link | None
		customer_primary_contact: DF.Link | None
		customer_type: DF.Literal["Company", "Individual", "Partnership"]
		default_commission_rate: DF.Float
		default_currency: DF.Link | None
		disabled: DF.Check
		dn_required: DF.Check
		email_id: DF.ReadOnly | None
		first_name: DF.ReadOnly | None
		gender: DF.Link | None
		image: DF.AttachImage | None
		is_frozen: DF.Check
		is_internal_customer: DF.Check
		language: DF.Link | None
		last_name: DF.ReadOnly | None
		loyalty_program_tier: DF.Data | None
		mobile_no: DF.ReadOnly | None
		naming_series: DF.Literal["CUST-.YYYY.-"]
		primary_address: DF.Text | None
		represents_company: DF.Link | None
		salutation: DF.Link | None
		so_required: DF.Check
		tax_id: DF.Data | None
		website: DF.Data | None
	# end: auto-generated types

	def onload(self):
		"""Load address and contacts in `__onload`"""
		load_address_and_contact(self)

	def autoname(self):
		cust_master_name = frappe.defaults.get_global_default("cust_master_name")
		if cust_master_name == "Customer Name":
			self.name = self.get_customer_name()
		elif cust_master_name == "Naming Series":
			set_name_by_naming_series(self)
		else:
			set_name_from_naming_options(frappe.get_meta(self.doctype).autoname, self)

	def get_customer_name(self):
		self.customer_name = cstr(self.customer_name).strip()
		if not self.customer_name:
			frappe.throw(_("Customer Name is mandatory"), frappe.MandatoryError)

		if frappe.db.get_value("GM Customer", self.customer_name) and not frappe.flags.in_import:
			count = frappe.db.sql(
				"""select ifnull(MAX(CAST(SUBSTRING_INDEX(name, ' ', -1) AS UNSIGNED)), 0) from `tabGM Customer`
				 where name like %s""",
				f"%{self.customer_name} - %",
				as_list=1,
			)[0][0]
			count = cint(count) + 1

			new_customer_name = f"{self.customer_name} - {cstr(count)}"

			msgprint(
				_("Changed customer name to '{}' as '{}' already exists.").format(
					new_customer_name, self.customer_name
				),
				title=_("Note"),
				indicator="yellow",
			)

			return new_customer_name

		return self.customer_name

	def validate(self):
		self.flags.is_new_doc = self.is_new()
		self.validate_internal_customer()
		self.validate_primary_contact_and_address()

	def validate_internal_customer(self):
		if not self.is_internal_customer:
			self.represents_company = ""

		if self.disabled:
			return

		internal_customer = frappe.db.get_value(
			"GM Customer",
			{
				"is_internal_customer": 1,
				"represents_company": self.represents_company,
				"disabled": 0,
				"name": ("!=", self.name),
			},
			"name",
		)

		if internal_customer:
			internal_customer_link = get_link_to_form("GM Customer", internal_customer)
			frappe.throw(
				_(
					"Internal Customer {0} already exists for {1}. Disable it to make this Customer internal."
				).format(
					internal_customer_link,
					frappe.bold(self.represents_company),
				),
				title=_("Internal Customer Already Exists"),
			)

	def validate_primary_contact_and_address(self):
		for fieldname, doctype in (
			("customer_primary_contact", "Contact"),
			("customer_primary_address", "Address"),
		):
			name = self.get(fieldname)
			if name and self.has_value_changed(fieldname) and not self.is_linked_to_self(doctype, name):
				frappe.throw(
					_("{0} {1} is not linked to Customer {2}").format(
						_(doctype), frappe.bold(name), frappe.bold(self.name)
					)
				)

	def is_linked_to_self(self, doctype, name):
		allowed_links = {("GM Customer", self.name)}

		links = frappe.get_all(
			"Dynamic Link",
			filters={"parenttype": doctype, "parent": name},
			fields=["link_doctype", "link_name"],
		)
		return any((link.link_doctype, link.link_name) in allowed_links for link in links)

	def on_update(self):
		self.create_primary_contact()
		self.create_primary_address()

	def create_primary_contact(self):
		if not self.customer_primary_contact:
			if self.mobile_no or self.email_id or self.first_name or self.last_name:
				contact = make_contact(self)
				self.db_set("customer_primary_contact", contact.name)
				self.db_set("mobile_no", self.mobile_no)
				self.db_set("email_id", self.email_id)

	def create_primary_address(self):
		from frappe.contacts.doctype.address.address import get_address_display

		if self.flags.is_new_doc and self.get("address_line1"):
			address = make_address(self)
			address_display = get_address_display(address.name)

			self.db_set("customer_primary_address", address.name)
			self.db_set("primary_address", address_display)

	def on_trash(self):
		if self.customer_primary_contact:
			self.db_set("customer_primary_contact", None)
		if self.customer_primary_address:
			self.db_set("customer_primary_address", None)

		delete_contact_and_address("GM Customer", self.name)

	def after_rename(self, olddn, newdn, merge=False):
		if frappe.defaults.get_global_default("cust_master_name") == "Customer Name":
			self.db_set("customer_name", newdn)


@deprecated
def create_contact(contact, party_type, party, email):
	"""Create contact based on given contact name"""
	first, middle, last = parse_full_name(contact)
	doc = frappe.get_doc(
		{
			"doctype": "Contact",
			"first_name": first,
			"middle_name": middle,
			"last_name": last,
			"is_primary_contact": 1,
		}
	)
	doc.append("email_ids", dict(email_id=email, is_primary=1))
	doc.append("links", dict(link_doctype=party_type, link_name=party))
	return doc.insert()


def make_contact(args, is_primary_contact=1):
	values = {
		"doctype": "Contact",
		"is_primary_contact": is_primary_contact,
		"links": [{"link_doctype": args.get("doctype"), "link_name": args.get("name")}],
	}

	party_type = args.customer_type if args.doctype == "GM Customer" else args.supplier_type
	party_name_key = "customer_name" if args.doctype == "GM Customer" else "supplier_name"

	if party_type == "Individual":
		first, middle, last = parse_full_name(args.get(party_name_key))
		values.update(
			{
				"first_name": first,
				"middle_name": middle,
				"last_name": last,
			}
		)
	else:
		values.update(
			{
				"company_name": args.get(party_name_key),
			}
		)

	contact = frappe.get_doc(values)

	if args.get("email_id"):
		contact.add_email(args.get("email_id"), is_primary=True)
	if args.get("mobile_no"):
		contact.add_phone(args.get("mobile_no"), is_primary_mobile_no=True)
	if args.get("first_name"):
		contact.first_name = args.get("first_name")
	if args.get("last_name"):
		contact.last_name = args.get("last_name")

	if flags := args.get("flags"):
		contact.insert(ignore_permissions=flags.get("ignore_permissions"))
	else:
		contact.insert()

	return contact


def make_address(args, is_primary_address=1, is_shipping_address=1):
	reqd_fields = []
	for field in ["city", "country"]:
		if not args.get(field):
			reqd_fields.append("<li>" + field.title() + "</li>")

	if reqd_fields:
		msg = _("Following fields are mandatory to create address:")
		frappe.throw(
			"{} <br><br> <ul>{}</ul>".format(msg, "\n".join(reqd_fields)),
			title=_("Missing Values Required"),
		)

	party_name_key = "customer_name" if args.doctype == "GM Customer" else "supplier_name"

	address = frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": args.get(party_name_key),
			"address_line1": args.get("address_line1"),
			"address_line2": args.get("address_line2"),
			"city": args.get("city"),
			"state": args.get("state"),
			"pincode": args.get("pincode"),
			"country": args.get("country"),
			"is_primary_address": is_primary_address,
			"is_shipping_address": is_shipping_address,
			"links": [{"link_doctype": args.get("doctype"), "link_name": args.get("name")}],
		}
	)

	if flags := args.get("flags"):
		address.insert(ignore_permissions=flags.get("ignore_permissions"))
	else:
		address.insert()

	return address


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_customer_primary(doctype, txt, searchfield, start, page_len, filters):
	customer = filters.get("customer")
	type = filters.get("type")

	# `type` is caller-supplied and was interpolated into qb.DocType(), so any doctype could be
	# joined to Dynamic Link and read. The two pickers send only these values.
	if type not in ("Contact", "Address"):
		frappe.throw(_("Invalid type"), frappe.PermissionError)

	# authorise the party, not Contact/Address: the `if_owner` row on Address would empty the picker rather than error
	frappe.has_permission("GM Customer", doc=customer, throw=True)

	type_doctype = qb.DocType(type)
	dlink = qb.DocType("Dynamic Link")

	query = (
		qb.from_(type_doctype)
		.join(dlink)
		.on(type_doctype.name == dlink.parent)
		.select(type_doctype.name)
		.where(
			(dlink.link_name == customer)
			& (type_doctype.name.like(f"%{txt}%"))
			& (dlink.link_doctype == "GM Customer")
		)
	)

	if type == "Contact":
		query = query.select(type_doctype.email_id)

	return query.run()


def parse_full_name(full_name: str) -> tuple[str, str | None, str | None]:
	"""Parse full name into first name, middle name and last name"""
	names = full_name.split()
	first_name = names[0]
	middle_name = " ".join(names[1:-1]) if len(names) > 2 else None
	last_name = names[-1] if len(names) > 1 else None

	return first_name, middle_name, last_name
