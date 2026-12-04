# Copyright (c) 2017, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder import Interval
from frappe.query_builder.functions import Count, CurDate, Date, UnixTimestamp
from frappe.utils import flt


class GMProject(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		actual_end_date: DF.Date | None
		actual_start_date: DF.Date | None
		actual_time: DF.Float
		collect_progress: DF.Check
		company: DF.Link
		copied_from: DF.Data | None
		customer: DF.Link | None
		daily_time_to_send: DF.Time | None
		day_to_send: DF.Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
		estimated_costing: DF.Currency
		expected_end_date: DF.Date | None
		expected_start_date: DF.Date | None
		first_email: DF.Time | None
		frequency: DF.Literal["Hourly", "Twice Daily", "Daily", "Weekly"]
		from_time: DF.Time | None
		gross_margin: DF.Currency
		is_active: DF.Literal["Yes", "No"]
		message: DF.Text | None
		naming_series: DF.Literal["PROJ-.####"]
		notes: DF.TextEditor | None
		per_gross_margin: DF.Percent
		percent_complete: DF.Percent
		percent_complete_method: DF.Literal["Manual", "Task Completion", "Task Progress", "Task Weight"]
		priority: DF.Literal["Medium", "Low", "High"]
		project_name: DF.Data
		second_email: DF.Time | None
		status: DF.Literal["Open", "On hold", "Completed", "Cancelled"]
		subject: DF.Data | None
		to_time: DF.Time | None
		total_billable_amount: DF.Currency
		total_billed_amount: DF.Currency
		total_consumed_material_cost: DF.Currency
		total_costing_amount: DF.Currency
		total_purchase_cost: DF.Currency
		total_sales_amount: DF.Currency
		weekly_time_to_send: DF.Time | None
	# end: auto-generated types

	def onload(self):
		self.set_onload(
			"activity_summary",
			frappe.db.sql(
				"""select activity_type,
			sum(hours) as total_hours
			from `tabGM Timesheet Detail` where project=%s and docstatus < 2 group by activity_type
			order by total_hours desc""",
				self.name,
				as_dict=True,
			),
		)

	def before_print(self, settings=None):
		self.onload()

	def validate(self):
		self.update_costing()
		self.update_percent_complete()
		self.validate_from_to_dates("expected_start_date", "expected_end_date")
		self.validate_from_to_dates("actual_start_date", "actual_end_date")

	def is_row_updated(self, row, existing_task_data, fields):
		if self.get("__islocal") or not existing_task_data:
			return True

		d = existing_task_data.get(row.task_id, {})

		for field in fields:
			if row.get(field) != d.get(field):
				return True

	def update_project(self):
		"""Called externally by Task"""
		self.update_percent_complete()
		self.update_costing()
		self.db_update()

	def update_percent_complete(self):
		if self.status == "Completed":
			if (
				len(frappe.get_all("GM Task", dict(project=self.name))) == 0
			):  # A project without tasks should be able to complete
				self.percent_complete_method = "Manual"
				self.percent_complete = 100

		if self.percent_complete_method == "Manual":
			if self.status == "Completed":
				self.percent_complete = 100
			elif flt(self.percent_complete) < 0 or flt(self.percent_complete) > 100:
				frappe.throw(_("% Complete must be between 0 and 100"))
			return

		total = frappe.db.count("GM Task", dict(project=self.name))

		if not total:
			self.percent_complete = 0
		else:
			if (self.percent_complete_method == "Task Completion" and total > 0) or (
				not self.percent_complete_method and total > 0
			):
				completed = frappe.db.sql(
					"""select count(name) from `tabGM Task` where
					project=%s and status in ('Cancelled', 'Completed')""",
					self.name,
				)[0][0]
				self.percent_complete = flt(flt(completed) / total * 100, 2)

			if self.percent_complete_method in ("Task Progress", "Task Weight") and total > 0:
				self.percent_complete = flt(self.get_task_progress(), 2)

		# don't update status if it is manually set to cancelled or on hold
		if self.status in ("Cancelled", "On hold"):
			return

		self.validate_completed_status()
		self.status = "Completed" if self.percent_complete == 100 else "Open"

	def validate_completed_status(self):
		"""Refuse a status set to Completed by hand while the tasks are not all done."""
		previous = self.get_doc_before_save()
		if not previous or previous.status == "Completed" or self.status != "Completed":
			return

		if flt(self.percent_complete) < 100:
			frappe.throw(
				_("Project {0} is only {1} complete. Complete or cancel its tasks first.").format(
					frappe.bold(self.name), frappe.format(self.percent_complete, {"fieldtype": "Percent"})
				),
				title=_("Cannot set Project to Completed"),
			)

	def get_task_progress(self) -> float:
		"""Average task progress, weighted for Task Weight. Completed and cancelled tasks count as done."""
		tasks = frappe.get_all(
			"GM Task", filters={"project": self.name}, fields=["status", "progress", "task_weight"]
		)
		weights = [flt(task.task_weight) for task in tasks]
		if self.percent_complete_method != "Task Weight" or not sum(weights):
			weights = [1] * len(tasks)

		progress = [
			100 if task.status in ("Completed", "Cancelled") else flt(task.progress) for task in tasks
		]
		return sum(p * w for p, w in zip(progress, weights, strict=True)) / sum(weights)

	def update_costing(self):
		from frappe.query_builder.functions import Max, Min, Sum

		TimesheetDetail = frappe.qb.DocType("GM Timesheet Detail")
		from_time_sheet = (
			frappe.qb.from_(TimesheetDetail)
			.select(
				Sum(TimesheetDetail.costing_amount).as_("costing_amount"),
				Sum(TimesheetDetail.billing_amount).as_("billing_amount"),
				Min(TimesheetDetail.from_time).as_("start_date"),
				Max(TimesheetDetail.to_time).as_("end_date"),
				Sum(TimesheetDetail.hours).as_("time"),
			)
			.where((TimesheetDetail.project == self.name) & (TimesheetDetail.docstatus == 1))
		).run(as_dict=True)[0]

		self.actual_start_date = from_time_sheet.start_date
		self.actual_end_date = from_time_sheet.end_date

		self.total_costing_amount = from_time_sheet.costing_amount
		self.total_billable_amount = from_time_sheet.billing_amount
		self.actual_time = from_time_sheet.time

		self.calculate_gross_margin()

	def calculate_gross_margin(self):
		expense_amount = (
			flt(self.total_costing_amount)
			+ flt(self.total_purchase_cost)
			+ flt(self.get("total_consumed_material_cost", 0))
		)

		self.gross_margin = flt(self.total_billed_amount) - expense_amount
		if self.total_billed_amount:
			self.per_gross_margin = (self.gross_margin / flt(self.total_billed_amount)) * 100
		else:
			self.per_gross_margin = 0

	def after_rename(self, old_name, new_name, merge=False):
		if old_name == self.copied_from:
			frappe.db.set_value("GM Project", new_name, "copied_from", new_name)


def get_timeline_data(doctype: str, name: str) -> dict[int, int]:
	"""Return timeline for attendance"""

	timesheet_detail = frappe.qb.DocType("GM Timesheet Detail")

	return dict(
		frappe.qb.from_(timesheet_detail)
		.select(UnixTimestamp(timesheet_detail.from_time), Count("*"))
		.where(timesheet_detail.project == name)
		.where(timesheet_detail.from_time > CurDate() - Interval(years=1))
		.where(timesheet_detail.docstatus < 2)
		.groupby(Date(timesheet_detail.from_time))
		.run()
	)


@frappe.whitelist(methods=["POST"])
def create_duplicate_project(prev_doc: str | dict, project_name: str):
	"""Create duplicate project based on the old project"""
	import json

	prev_doc = json.loads(prev_doc)

	source_name = prev_doc.get("name")
	if not source_name:
		frappe.throw(_("Save the Project before duplicating it"))

	# prev_doc is caller-supplied, but the tasks below are read from the db by name
	frappe.has_permission("GM Project", "read", source_name, throw=True)

	if project_name == source_name:
		frappe.throw(_("Use a name that is different from previous project name"))

	# change the copied doc name to new project name
	project = frappe.copy_doc(prev_doc)
	project.name = project_name
	project.project_name = project_name
	project.insert()

	copy_tasks(source_name, project.name)


def copy_tasks(source_project: str, target_project: str):
	"""Copy the tasks of a project, pointing parent tasks at the copies."""
	source_tasks = [
		frappe.get_doc("GM Task", name)
		for name in frappe.get_all(
			"GM Task", filters={"project": source_project}, order_by="lft", pluck="name"
		)
	]

	copied_names = {}
	for source_task in source_tasks:
		task = frappe.copy_doc(source_task)
		task.project = target_project
		task.parent_task = copied_names.get(task.parent_task)
		copied_names[source_task.name] = task.insert().name


@frappe.whitelist()
def create_kanban_board_if_not_exists(project: str) -> str:
	from frappe.desk.doctype.kanban_board.kanban_board import quick_kanban_board
	from frappe.model.naming import append_number_if_name_exists

	project = frappe.get_doc("GM Project", project)
	project.check_permission("read")

	if board := get_project_kanban_board(project.name):
		return board

	board_name = append_number_if_name_exists("Kanban Board", project.project_name)
	return quick_kanban_board("GM Task", board_name, "status", project.name).name


def get_project_kanban_board(project: str) -> str | None:
	for board in frappe.get_list(
		"Kanban Board", filters={"reference_doctype": "GM Task"}, fields=["name", "filters"]
	):
		filters = frappe.parse_json(board.filters or "[]")
		if any(isinstance(f, list) and f[1:4] == ["project", "=", project] for f in filters):
			return board.name


@frappe.whitelist(methods=["POST"])
def set_project_status(project: str, status: str):
	"""
	set status for project and all related tasks
	"""
	if status not in ("Completed", "Cancelled"):
		frappe.throw(_("Status must be Cancelled or Completed"))

	project = frappe.get_doc("GM Project", project)
	project.check_permission("write")

	# child tasks first (higher lft in the nested set), then their parents
	for task_name in frappe.get_all(
		"GM Task",
		filters={"project": project.name, "status": ["!=", status]},
		order_by="lft desc",
		pluck="name",
	):
		task = frappe.get_doc("GM Task", task_name)
		task.status = status
		task.flags.ignore_reschedule = True
		task.save(ignore_permissions=True)

	project.status = status
	project.save()


@frappe.whitelist()
def update_costing_and_billing(project: str | None = None):
	project = frappe.get_doc("GM Project", project)
	project.check_permission("write")
	project.update_costing()
	project.db_update()
