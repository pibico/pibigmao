# Copyright (c) 2021, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import (
	cint,
	cstr,
	formatdate,
	getdate,
	now_datetime,
	strip,
	strip_html,
)

from pibigmao.gmao_erpnext.doctype.gm_uom.gm_uom import validate_uoms_are_enabled


class DataValidationError(frappe.ValidationError):
	pass


class GMItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		allow_alternative_item: DF.Check
		allow_negative_stock: DF.Check
		asset_naming_series: DF.Literal[None]
		auto_create_assets: DF.Check
		batch_number_series: DF.Data | None
		country_of_origin: DF.Link | None
		create_new_batch: DF.Check
		customer: DF.Link | None
		customer_code: DF.SmallText | None
		default_manufacturer_part_no: DF.Data | None
		default_material_request_type: DF.Literal[
			"Purchase", "Material Transfer", "Material Issue", "Manufacture", "Customer Provided"
		]
		delivered_by_supplier: DF.Check
		description: DF.TextEditor | None
		disabled: DF.Check
		enable_deferred_expense: DF.Check
		enable_deferred_revenue: DF.Check
		end_of_life: DF.Date | None
		grant_commission: DF.Check
		has_batch_no: DF.Check
		has_expiry_date: DF.Check
		has_serial_no: DF.Check
		has_variants: DF.Check
		image: DF.AttachImage | None
		include_item_in_manufacturing: DF.Check
		inspection_required_before_delivery: DF.Check
		inspection_required_before_purchase: DF.Check
		is_customer_provided_item: DF.Check
		is_fixed_asset: DF.Check
		is_grouped_asset: DF.Check
		is_purchase_item: DF.Check
		is_sales_item: DF.Check
		is_stock_item: DF.Check
		is_sub_contracted_item: DF.Check
		item_code: DF.Data
		item_group: DF.Link
		item_name: DF.Data | None
		last_purchase_rate: DF.Float
		lead_time_days: DF.Int
		max_discount: DF.Float
		min_order_qty: DF.Float
		naming_series: DF.Literal["STO-ITEM-.YYYY.-"]
		no_of_months: DF.Int
		no_of_months_exp: DF.Int
		opening_stock: DF.Float
		over_billing_allowance: DF.Float
		over_delivery_receipt_allowance: DF.Float
		purchase_uom: DF.Link | None
		retain_sample: DF.Check
		safety_stock: DF.Float
		sales_uom: DF.Link | None
		sample_quantity: DF.Int
		serial_no_series: DF.Data | None
		shelf_life_in_days: DF.Int
		standard_rate: DF.Currency
		stock_uom: DF.Link
		total_projected_qty: DF.Float
		valuation_method: DF.Literal["", "FIFO", "Moving Average", "LIFO"]
		valuation_rate: DF.Currency
		variant_based_on: DF.Literal["Item Attribute", "Manufacturer"]
		variant_of: DF.Link | None
		warranty_period: DF.Data | None
		weight_per_unit: DF.Float
		weight_uom: DF.Link | None
	# end: auto-generated types

	def autoname(self):
		if frappe.db.get_default("item_naming_by") == "Naming Series":
			if not self.variant_of or not self.item_code:
				from frappe.model.naming import set_name_by_naming_series

				set_name_by_naming_series(self)
				self.item_code = self.name

		self.item_code = strip(self.item_code)
		self.name = self.item_code

	def validate(self):
		if not self.item_name:
			self.item_name = self.item_code

		if not strip_html(cstr(self.description)).strip():
			self.description = self.item_name

		self.validate_uom()
		self.validate_item_type()
		self.validate_naming_series()
		self.validate_shelf_life()

		self.validate_variant()
		self.validate_has_variants()
		self.validate_variant_based_on_change()
		self.validate_fixed_asset()
		self.clear_retain_sample()
		self.validate_retain_sample()
		self.validate_customer_provided_part()

		if not self.is_new():
			self.old_item_group = frappe.db.get_value(self.doctype, self.name, "item_group")

	def validate_customer_provided_part(self):
		if self.is_customer_provided_item:
			if self.is_purchase_item:
				frappe.throw(_('"Customer Provided Item" cannot be Purchase Item also'))
			if self.valuation_rate:
				frappe.throw(_('"Customer Provided Item" cannot have Valuation Rate'))
			self.default_material_request_type = "Customer Provided"

	def validate_fixed_asset(self):
		if self.is_fixed_asset and self.is_stock_item:
			frappe.throw(_("Fixed Asset Item must be a non-stock item."))

	def validate_retain_sample(self):
		if self.retain_sample and not self.has_batch_no:
			frappe.throw(
				_(
					"{0} Retain Sample is based on batch, please check Has Batch No to retain sample of item"
				).format(self.item_code)
			)

	def validate_shelf_life(self):
		if (
			self.has_batch_no
			and self.has_expiry_date
			and self.create_new_batch
			and cint(self.shelf_life_in_days) <= 0
		):
			frappe.throw(
				_("{0} must be greater than zero.").format(
					self.get_label_from_fieldname("shelf_life_in_days")
				)
			)

	def clear_retain_sample(self):
		if not self.has_batch_no:
			self.retain_sample = False

		if not self.retain_sample:
			self.sample_quantity = 0

	def validate_item_type(self):
		if self.has_serial_no == 1 and self.is_stock_item == 0 and not self.is_fixed_asset:
			frappe.throw(_("'Has Serial No' can not be 'Yes' for non-stock item"))

		if self.has_serial_no == 0 and self.serial_no_series:
			self.serial_no_series = None

	def validate_naming_series(self):
		for field in ["serial_no_series", "batch_number_series"]:
			series = self.get(field)
			if series and "#" in series and "." not in series:
				frappe.throw(
					_("Invalid naming series (. missing) for {0}").format(
						frappe.bold(self.meta.get_field(field).label)
					)
				)

	def on_trash(self):
		for variant_of in frappe.get_all("GM Item", filters={"variant_of": self.name}):
			frappe.delete_doc("GM Item", variant_of.name)

	def before_rename(self, old_name, new_name, merge=False):
		if self.item_name == old_name:
			frappe.db.set_value("GM Item", old_name, "item_name", new_name)

		if merge:
			self.validate_properties_before_merge(new_name)

	def after_rename(self, old_name, new_name, merge):
		frappe.db.set_value("GM Item", new_name, "item_code", new_name)

	def validate_properties_before_merge(self, new_name):
		# Validate properties before merging
		if not frappe.db.exists("GM Item", new_name):
			frappe.throw(_("Item {0} does not exist").format(new_name))

		field_list = [
			"stock_uom",
			"is_stock_item",
			"has_serial_no",
			"has_batch_no",
			"has_variants",
			"variant_of",
		]
		new_properties = [cstr(d) for d in frappe.db.get_value("GM Item", new_name, field_list)]

		if self.has_variants or cint(frappe.db.get_value("GM Item", new_name, "has_variants")):
			frappe.throw(_("Templates cannot be merged"), title=_("Cannot Merge"), exc=DataValidationError)

		if new_properties != [cstr(self.get(field)) for field in field_list]:
			msg = _("To merge, following properties must be same for both items")
			msg += ": \n" + ", ".join([_(self.meta.get_label(fld)) for fld in field_list])
			frappe.throw(msg, title=_("Cannot Merge"), exc=DataValidationError)

	def validate_variant(self):
		if self.variant_of:
			has_variants = frappe.db.get_value("GM Item", self.variant_of, "has_variants")
			if not has_variants:
				frappe.throw(_("Item {0} is not a template item.").format(frappe.bold(self.variant_of)))

	def validate_has_variants(self):
		if not self.has_variants and frappe.db.get_value("GM Item", self.name, "has_variants"):
			if frappe.db.exists("GM Item", {"variant_of": self.name}):
				frappe.throw(_("Item has variants."))

	def validate_variant_based_on_change(self):
		if not self.is_new() and (
			self.variant_of or (self.has_variants and frappe.get_all("GM Item", {"variant_of": self.name}))
		):
			if self.variant_based_on != frappe.db.get_value("GM Item", self.name, "variant_based_on"):
				frappe.throw(_("Variant Based On cannot be changed"))

	def validate_uom(self):
		validate_uoms_are_enabled([self.stock_uom])
		if self.variant_of:
			template_uom = frappe.db.get_value("GM Item", self.variant_of, "stock_uom")
			if template_uom != self.stock_uom:
				frappe.throw(
					_("Default Unit of Measure for Variant '{0}' must be same as in Template '{1}'").format(
						self.stock_uom, template_uom
					)
				)


def validate_end_of_life(item_code, end_of_life=None, disabled=None):
	if (not end_of_life) or (disabled is None):
		end_of_life, disabled = frappe.db.get_value("GM Item", item_code, ["end_of_life", "disabled"])

	if end_of_life and end_of_life != "0000-00-00" and getdate(end_of_life) <= now_datetime().date():
		frappe.throw(
			_("Item {0} has reached its end of life on {1}").format(item_code, formatdate(end_of_life))
		)

	if disabled:
		frappe.throw(_("Item {0} is disabled").format(item_code))


def validate_is_stock_item(item_code, is_stock_item=None):
	if not is_stock_item:
		is_stock_item = frappe.db.get_value("GM Item", item_code, "is_stock_item")

	if is_stock_item != 1:
		frappe.throw(_("Item {0} is not a stock Item").format(item_code))


def validate_cancelled_item(item_code, docstatus=None):
	if docstatus is None:
		docstatus = frappe.db.get_value("GM Item", item_code, "docstatus")

	if docstatus == 2:
		frappe.throw(_("Item {0} is cancelled").format(item_code))


@frappe.whitelist()
def get_item_details(item_code, company=None):
	# deliberately not an `ignore_permissions` argument: this is whitelisted, so a caller could
	# pass it and skip the check. _get_item_details is the unguarded in-process helper.
	return _get_item_details(item_code, company, ignore_permissions=False)


def _get_item_details(item_code, company=None, ignore_permissions=True):
	doc = frappe.get_cached_doc("GM Item", item_code)
	if not ignore_permissions:
		# the whole Item document is returned below, so authorise the record itself
		doc.check_permission()

	out = frappe._dict()
	out.update(doc.as_dict())

	return out
