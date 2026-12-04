# Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt


import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, nowdate


class GMQuotation(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		from pibigmao.gmao_erpnext.doctype.gm_quotation_item.gm_quotation_item import GMQuotationItem

		additional_discount_percentage: DF.Float
		address_display: DF.SmallText | None
		amended_from: DF.Link | None
		apply_discount_on: DF.Literal["", "Grand Total", "Net Total"]
		auto_repeat: DF.Link | None
		base_discount_amount: DF.Currency
		base_grand_total: DF.Currency
		base_in_words: DF.Data | None
		base_net_total: DF.Currency
		base_rounded_total: DF.Currency
		base_rounding_adjustment: DF.Currency
		base_total: DF.Currency
		base_total_taxes_and_charges: DF.Currency
		company: DF.Link
		company_address: DF.Link | None
		company_address_display: DF.SmallText | None
		company_contact_person: DF.Link | None
		contact_display: DF.SmallText | None
		contact_email: DF.Data | None
		contact_mobile: DF.SmallText | None
		contact_person: DF.Link | None
		conversion_rate: DF.Float
		currency: DF.Link
		customer_address: DF.Link | None
		customer_name: DF.Data | None
		disable_rounded_total: DF.Check
		discount_amount: DF.Currency
		enq_det: DF.Text | None
		grand_total: DF.Currency
		group_same_items: DF.Check
		has_unit_price_items: DF.Check
		ignore_pricing_rule: DF.Check
		in_words: DF.Data | None
		items: DF.Table[GMQuotationItem]
		language: DF.Data | None
		letter_head: DF.Link | None
		named_place: DF.Data | None
		naming_series: DF.Literal["SAL-QTN-.YYYY.-"]
		net_total: DF.Currency
		order_lost_reason: DF.SmallText | None
		order_type: DF.Literal["", "Sales", "Maintenance", "Shopping Cart"]
		other_charges_calculation: DF.TextEditor | None
		party_name: DF.DynamicLink | None
		plc_conversion_rate: DF.Float
		price_list_currency: DF.Link
		quotation_to: DF.Link
		rounded_total: DF.Currency
		rounding_adjustment: DF.Currency
		scan_barcode: DF.Data | None
		select_print_heading: DF.Link | None
		shipping_address: DF.SmallText | None
		shipping_address_name: DF.Link | None
		status: DF.Literal[
			"Draft", "Open", "Replied", "Partially Ordered", "Ordered", "Lost", "Cancelled", "Expired"
		]
		terms: DF.TextEditor | None
		title: DF.Data | None
		total: DF.Currency
		total_net_weight: DF.Float
		total_qty: DF.Float
		total_taxes_and_charges: DF.Currency
		transaction_date: DF.Date
		valid_till: DF.Date | None
	# end: auto-generated types

	def set_indicator(self):
		if self.docstatus == 1:
			self.indicator_color = "blue"
			self.indicator_title = "Submitted"
		if self.valid_till and getdate(self.valid_till) < getdate(nowdate()):
			self.indicator_color = "gray"
			self.indicator_title = "Expired"

	def validate(self):
		self.set_status()
		self.validate_valid_till()
		self.set_customer_name()
		self.calculate_totals()

	def validate_valid_till(self):
		if self.valid_till and getdate(self.valid_till) < getdate(self.transaction_date):
			frappe.throw(_("Valid till date cannot be before transaction date"))

	def set_customer_name(self):
		if self.party_name and self.quotation_to == "GM Customer":
			self.customer_name = frappe.db.get_value("GM Customer", self.party_name, "customer_name")

	def calculate_totals(self):
		"""Simple totals: amount = qty * rate per row, no taxes, discounts or pricing rules."""
		conversion_rate = flt(self.conversion_rate) or 1
		self.total_qty = self.total = 0
		for row in self.get("items"):
			row.amount = row.net_amount = flt(row.qty) * flt(row.rate)
			row.net_rate = flt(row.rate)
			row.base_rate = row.base_net_rate = flt(row.rate) * conversion_rate
			row.base_amount = row.base_net_amount = row.amount * conversion_rate
			self.total_qty += flt(row.qty)
			self.total += row.amount

		self.net_total = self.grand_total = self.total
		self.base_total = self.base_net_total = self.base_grand_total = self.total * conversion_rate

	def set_status(self, update=False, status=None, update_modified=True):
		if self.is_new():
			if self.get("amended_from"):
				self.status = "Draft"
			return

		if status and update:
			self.db_set("status", status)

		if self.docstatus == 0:
			self.status = "Draft"
		elif self.docstatus == 2:
			self.status = "Cancelled"
		elif self.status not in ("Lost", "Expired"):
			self.status = "Open"

		if update:
			self.db_set("status", self.status, update_modified=update_modified)

	@frappe.whitelist()
	def declare_enquiry_lost(self, detailed_reason: str | None = None):
		self.check_permission("write")

		if self.docstatus != 1:
			frappe.throw(_("Only a submitted Quotation can be set as Lost."))

		self.db_set("status", "Lost")
		if detailed_reason:
			self.db_set("order_lost_reason", detailed_reason)
		self.notify_update()

	def on_submit(self):
		self.set_status(update=True)

	def on_cancel(self):
		self.set_status(update=True)

	def on_recurring(self, reference_doc, auto_repeat_doc):
		self.valid_till = None


@frappe.whitelist()
def set_expired_status():
	# submitted non expired quotations whose validity has ended
	frappe.db.set_value(
		"GM Quotation",
		{
			"docstatus": 1,
			"status": ("not in", ["Expired", "Lost"]),
			"valid_till": ("<", nowdate()),
		},
		"status",
		"Expired",
		update_modified=False,
	)
