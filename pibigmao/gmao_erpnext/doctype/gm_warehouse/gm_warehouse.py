# Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt

import frappe
from frappe import _, throw
from frappe.contacts.address_and_contact import load_address_and_contact
from frappe.utils import cint
from frappe.utils.nestedset import NestedSet
from pypika.terms import ExistsCriterion


class GMWarehouse(NestedSet):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		address_line_1: DF.Data | None
		address_line_2: DF.Data | None
		city: DF.Data | None
		company: DF.Link
		default_in_transit_warehouse: DF.Link | None
		disabled: DF.Check
		email_id: DF.Data | None
		is_group: DF.Check
		lft: DF.Int
		mobile_no: DF.Data | None
		old_parent: DF.Link | None
		parent_warehouse: DF.Link | None
		phone_no: DF.Data | None
		pin: DF.Data | None
		rgt: DF.Int
		state: DF.Data | None
		warehouse_name: DF.Data
	# end: auto-generated types

	nsm_parent_field = "parent_warehouse"

	def autoname(self):
		if self.company:
			suffix = " - " + frappe.get_cached_value("GM Company", self.company, "abbr")
			if not self.warehouse_name.endswith(suffix):
				self.name = self.warehouse_name + suffix
				return

		self.name = self.warehouse_name

	def onload(self):
		load_address_and_contact(self)

	def validate(self):
		self.validate_group_conversion()
		self.validate_company_change()
		self.validate_parent_warehouse()
		self.validate_default_in_transit_warehouse()

	def validate_default_in_transit_warehouse(self):
		if not self.default_in_transit_warehouse:
			return

		transit = frappe.db.get_value(
			"GM Warehouse",
			self.default_in_transit_warehouse,
			["is_group", "company"],
			as_dict=True,
		)
		if transit.is_group or transit.company != self.company:
			throw(
				_(
					"Default In-Transit Warehouse {0} must be a Transit ledger warehouse of Company {1}"
				).format(frappe.bold(self.default_in_transit_warehouse), frappe.bold(self.company))
			)

	def validate_parent_warehouse(self):
		if not self.parent_warehouse:
			return

		parent = frappe.db.get_value(
			"GM Warehouse", self.parent_warehouse, ["is_group", "company"], as_dict=True
		)
		if not parent.is_group or (parent.company and parent.company != self.company):
			throw(
				_("Parent Warehouse {0} must be a group warehouse of Company {1}").format(
					frappe.bold(self.parent_warehouse), frappe.bold(self.company)
				)
			)

	def validate_company_change(self):
		if self.is_new() or not self.has_value_changed("company"):
			return

		if self.check_if_child_exists():
			throw(
				_("Company cannot be changed for Warehouse {0} as it has child warehouses").format(
					frappe.bold(self.name)
				)
			)

	def validate_group_conversion(self):
		if self.is_new() or not self.has_value_changed("is_group"):
			return

		if not self.is_group and self.check_if_child_exists():
			throw(_("Warehouses with child nodes cannot be converted to ledger"))

	def on_update(self):
		super().on_update()

	def update_nsm_model(self):
		frappe.utils.nestedset.update_nsm(self)

	def on_trash(self):
		if self.check_if_child_exists():
			throw(_("Child warehouse exists for this warehouse. You can not delete this warehouse."))

		self.update_nsm_model()

	def check_if_child_exists(self):
		return frappe.db.exists("GM Warehouse", {"parent_warehouse": self.name})

	def convert_to_group_or_ledger(self):
		if self.is_group:
			self.convert_to_ledger()
		else:
			self.convert_to_group()

	def convert_to_ledger(self):
		if self.check_if_child_exists():
			frappe.throw(_("Warehouses with child nodes cannot be converted to ledger"))
		else:
			self.is_group = 0
			self.save()
			return 1

	def convert_to_group(self):
		self.is_group = 1
		self.save()
		return 1


@frappe.whitelist()
def get_children(doctype, parent=None, company=None, is_root=False):
	if is_root:
		parent = ""

	fields = ["name as value", "is_group as expandable"]
	filters = [
		["ifnull(`parent_warehouse`, '')", "=", parent],
		["company", "in", (company, None, "")],
	]

	return frappe.get_list(doctype, fields=fields, filters=filters, order_by="name")


@frappe.whitelist(methods=["POST"])
def add_node():
	from frappe.desk.treeview import make_tree_args

	args = make_tree_args(**frappe.form_dict)

	if cint(args.is_root):
		args.parent_warehouse = None

	frappe.get_doc(args).insert()


@frappe.whitelist()
def convert_to_group_or_ledger(docname=None):
	if not docname:
		docname = frappe.form_dict.docname

	# converting a warehouse between group and ledger restructures the tree, so it needs write on
	# the warehouse being converted
	warehouse = frappe.get_doc("GM Warehouse", docname)
	warehouse.check_permission("write")

	return warehouse.convert_to_group_or_ledger()


def get_child_warehouses(warehouse):
	from frappe.utils.nestedset import get_descendants_of

	children = get_descendants_of("GM Warehouse", warehouse, ignore_permissions=True, order_by="lft")
	return [*children, warehouse]  # append self for backward compatibility


# Will be use for frappe.qb
def apply_warehouse_filter(query, sle, filters):
	if not (warehouses := filters.get("warehouse")):
		return query

	warehouse_table = frappe.qb.DocType("GM Warehouse")

	if isinstance(warehouses, str):
		warehouses = [warehouses]

	warehouse_range = frappe.get_all(
		"GM Warehouse",
		filters={
			"name": ("in", warehouses),
		},
		fields=["lft", "rgt"],
		as_list=True,
	)

	child_query = frappe.qb.from_(warehouse_table).select(warehouse_table.name)

	range_conditions = [
		(warehouse_table.lft >= lft) & (warehouse_table.rgt <= rgt) for lft, rgt in warehouse_range
	]

	combined_condition = range_conditions[0]
	for condition in range_conditions[1:]:
		combined_condition = combined_condition | condition

	child_query = child_query.where(combined_condition).where(warehouse_table.name == sle.warehouse)

	query = query.where(ExistsCriterion(child_query))

	return query
