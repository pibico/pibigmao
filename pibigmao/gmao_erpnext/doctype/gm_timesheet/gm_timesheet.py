# Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt


import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.desk.reportview import get_match_cond
from frappe.utils import (
	add_to_date,
	cint,
	cstr,
	flt,
	get_datetime,
	getdate,
	time_diff_in_hours,
	time_diff_in_seconds,
)


class OverlapError(frappe.ValidationError):
	pass


class OverWorkLoggedError(frappe.ValidationError):
	pass


class GMTimesheet(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		from pibigmao.gmao_erpnext.doctype.gm_timesheet_detail.gm_timesheet_detail import (
			GMTimesheetDetail,
		)

		amended_from: DF.Link | None
		base_total_billable_amount: DF.Currency
		base_total_billed_amount: DF.Currency
		base_total_costing_amount: DF.Currency
		company: DF.Link | None
		currency: DF.Link | None
		customer: DF.Link | None
		employee: DF.Link | None
		employee_name: DF.Data | None
		end_date: DF.Date | None
		exchange_rate: DF.Float
		naming_series: DF.Literal["TS-.YYYY.-"]
		note: DF.TextEditor | None
		parent_project: DF.Link | None
		per_billed: DF.Percent
		start_date: DF.Date | None
		status: DF.Literal[
			"Draft", "Submitted", "Partially Billed", "Billed", "Payslip", "Completed", "Cancelled"
		]
		time_logs: DF.Table[GMTimesheetDetail]
		title: DF.Data | None
		total_billable_amount: DF.Currency
		total_billable_hours: DF.Float
		total_billed_amount: DF.Currency
		total_billed_hours: DF.Float
		total_costing_amount: DF.Currency
		total_hours: DF.Float
		user: DF.Link | None
	# end: auto-generated types

	def validate(self):
		self.set_status()
		self.set_user()
		self.validate_dates()
		self.calculate_hours()
		self.validate_time_logs()
		self.check_task_and_project_access(self.time_logs)
		self.update_cost()
		self.calculate_total_amounts()
		self.calculate_percentage_billed()
		self.set_dates()

	def calculate_hours(self):
		for row in self.time_logs:
			if row.to_time and row.from_time:
				row.hours = time_diff_in_hours(row.to_time, row.from_time)

	def calculate_total_amounts(self):
		self.total_hours = 0.0
		self.total_billable_hours = 0.0
		self.total_billed_hours = 0.0
		self.total_billable_amount = self.base_total_billable_amount = 0.0
		self.total_costing_amount = self.base_total_costing_amount = 0.0
		self.total_billed_amount = self.base_total_billed_amount = 0.0

		for d in self.get("time_logs"):
			self.update_billing_hours(d)
			self.update_time_rates(d)

			self.total_hours += flt(d.hours)
			self.total_costing_amount += flt(d.costing_amount)
			self.base_total_costing_amount += flt(d.base_costing_amount)
			if d.is_billable:
				self.total_billable_hours += flt(d.billing_hours)
				self.total_billable_amount += flt(d.billing_amount)
				self.base_total_billable_amount += flt(d.base_billing_amount)

	def calculate_percentage_billed(self):
		self.per_billed = 0
		if self.total_billed_amount > 0 and self.total_billable_amount > 0:
			self.per_billed = (self.total_billed_amount * 100) / self.total_billable_amount
		elif self.total_billed_hours > 0 and self.total_billable_hours > 0:
			self.per_billed = (self.total_billed_hours * 100) / self.total_billable_hours

	def update_billing_hours(self, args):
		if args.is_billable:
			if flt(args.billing_hours) == 0.0:
				args.billing_hours = args.hours
			elif flt(args.billing_hours) > flt(args.hours):
				frappe.msgprint(
					_("Warning - Row {0}: Billing Hours are more than Actual Hours").format(args.idx),
					indicator="orange",
					alert=True,
				)
		else:
			args.billing_hours = 0

	def set_status(self):
		self.status = {"0": "Draft", "1": "Submitted", "2": "Cancelled"}[str(self.docstatus or 0)]

		if flt(self.per_billed, self.precision("per_billed")) >= 100.0:
			self.status = "Billed"

		if 0.0 < flt(self.per_billed, self.precision("per_billed")) < 100.0:
			self.status = "Partially Billed"

	def set_user(self):
		self.user = frappe.db.get_value("GM Employee", self.employee, "user_id") if self.employee else self.owner

	def set_dates(self):
		if self.docstatus < 2 and self.time_logs:
			start_date = min(getdate(d.from_time) for d in self.time_logs)
			end_date = max(getdate(d.to_time) for d in self.time_logs)

			if start_date and end_date:
				self.start_date = getdate(start_date)
				self.end_date = getdate(end_date)

	def before_cancel(self):
		self.set_status()
		# cancel does not run validate, but still saves the rows it is sent
		if self.get_time_logs_that_change_totals():
			frappe.throw(
				_("Time logs cannot be changed when a Timesheet is cancelled."),
				title=_("Cannot Cancel Timesheet"),
			)
		self.check_task_and_project_access(self.time_logs)

	def on_cancel(self):
		self.update_task_and_project()

	def on_submit(self):
		self.validate_mandatory_fields()
		self.update_task_and_project()

	def validate_mandatory_fields(self):
		for data in self.time_logs:
			if not data.from_time and not data.to_time:
				frappe.throw(_("Row {0}: From Time and To Time is mandatory.").format(data.idx))

			if not data.activity_type and self.employee:
				frappe.throw(_("Row {0}: Activity Type is mandatory.").format(data.idx))

			if flt(data.hours) == 0.0:
				frappe.throw(_("Row {0}: Hours value must be greater than zero.").format(data.idx))

	def update_task_and_project(self):
		tasks, projects = [], []

		for data in self.time_logs:
			if data.task and data.task not in tasks:
				task = frappe.get_doc("GM Task", data.task)
				task.update_time_and_costing()
				task.save(ignore_permissions=True)
				tasks.append(data.task)

			if data.project and data.project not in projects:
				projects.append(data.project)

		for project in projects:
			project_doc = frappe.get_doc("GM Project", project)
			project_doc.update_project()
			project_doc.save(ignore_permissions=True)

	def validate_dates(self):
		for data in self.time_logs:
			if flt(data.hours) < 0:
				frappe.throw(_("Row {0}: Hours value must be greater than zero.").format(data.idx))
			if data.from_time and data.to_time and time_diff_in_hours(data.to_time, data.from_time) < 0:
				frappe.throw(_("To date cannot be before from date"))

	def validate_time_logs(self):
		for data in self.get("time_logs"):
			self.set_to_time(data)
			self.validate_overlap(data)
			self.set_project(data)
			self.validate_project(data)
			self.validate_activity_type(data)

	def validate_activity_type(self, data):
		if data.activity_type and frappe.get_cached_value("GM Project Activity Type", data.activity_type, "disabled"):
			frappe.throw(
				_("Row {0}: Activity Type {1} is disabled").format(data.idx, frappe.bold(data.activity_type))
			)

	def set_to_time(self, data):
		if not (data.from_time and data.hours):
			return

		_to_time = get_datetime(add_to_date(data.from_time, hours=data.hours, as_datetime=True))
		if abs(time_diff_in_seconds(_to_time, data.to_time)) >= 1:
			data.to_time = _to_time

	def get_time_logs_that_change_totals(self):
		"""Saved and new versions of the rows whose values used in totals change, and the removed rows."""
		previous = self.get_doc_before_save()
		saved_rows = {row.name: row for row in previous.time_logs} if previous else {}
		changed = []
		for row in self.time_logs:
			saved_row = saved_rows.pop(row.name, None)
			if get_values_used_in_totals(row) != get_values_used_in_totals(saved_row):
				changed.extend(log for log in (row, saved_row) if log)
		return changed + list(saved_rows.values())

	def check_task_and_project_access(self, time_logs):
		"""update_task_and_project saves the Task and Project of these rows ignoring permissions,
		so the user must be allowed to pick them."""
		if self.flags.ignore_permissions:
			return

		tasks = {log.task for log in time_logs if log.task}
		projects = {log.project for log in time_logs if log.project}
		# saving a task also recalculates the project it is in now
		if tasks:
			projects.update(
				project
				for project in frappe.get_all("GM Task", filters={"name": ["in", list(tasks)]}, pluck="project")
				if project
			)

		for task in tasks:
			_require_permission("GM Task", task, "select")
		for project in projects:
			_require_permission("GM Project", project, "select")

	def validate_overlap(self, data):
		self.validate_overlap_for("user", data, self.user)
		self.validate_overlap_for("employee", data, self.employee)

	def set_project(self, data):
		data.project = data.project or frappe.db.get_value("GM Task", data.task, "project")

	def validate_project(self, data):
		if self.parent_project and self.parent_project != data.project:
			frappe.throw(
				_("Row {0}: Project must be same as the one set in the Timesheet: {1}.").format(
					data.idx, self.parent_project
				)
			)

	def validate_overlap_for(self, fieldname, args, value, ignore_validation=False):
		if not value or ignore_validation:
			return

		existing = self.get_overlap_for(fieldname, args, value)
		if existing:
			frappe.throw(
				_("Row {0}: From Time and To Time of {1} is overlapping with {2}").format(
					args.idx, self.name, existing.name
				),
				OverlapError,
			)

	def get_overlap_for(self, fieldname, args, value):
		timesheet = frappe.qb.DocType("GM Timesheet")
		timelog = frappe.qb.DocType("GM Timesheet Detail")

		from_time = get_datetime(args.from_time)
		to_time = get_datetime(args.to_time)

		existing = (
			frappe.qb.from_(timesheet)
			.join(timelog)
			.on(timelog.parent == timesheet.name)
			.select(
				timesheet.name.as_("name"), timelog.from_time.as_("from_time"), timelog.to_time.as_("to_time")
			)
			.where(
				(timelog.name != (args.name or "No Name"))
				& (timesheet.name != (args.parent or "No Name"))
				& (timesheet.docstatus < 2)
				& (timesheet[fieldname] == value)
				& (
					((from_time > timelog.from_time) & (from_time < timelog.to_time))
					| ((to_time > timelog.from_time) & (to_time < timelog.to_time))
					| ((from_time <= timelog.from_time) & (to_time >= timelog.to_time))
				)
			)
		).run(as_dict=True)

		if self.check_internal_overlap(fieldname, args):
			return self

		return existing[0] if existing else None

	def check_internal_overlap(self, fieldname, args):
		for time_log in self.time_logs:
			if not (time_log.from_time and time_log.to_time and args.from_time and args.to_time):
				continue

			from_time = get_datetime(time_log.from_time)
			to_time = get_datetime(time_log.to_time)
			args_from_time = get_datetime(args.from_time)
			args_to_time = get_datetime(args.to_time)

			if (
				(args.get(fieldname) == time_log.get(fieldname))
				and (args.idx != time_log.idx)
				and (
					(args_from_time > from_time and args_from_time < to_time)
					or (args_to_time > from_time and args_to_time < to_time)
					or (args_from_time <= from_time and args_to_time >= to_time)
				)
			):
				return True
		return False

	def update_cost(self):
		for data in self.time_logs:
			self.update_billing_hours(data)
			needs_rate = not flt(data.costing_rate) or (data.is_billable and not flt(data.billing_rate))
			rate = (
				_get_activity_cost(data.activity_type)
				if data.activity_type and needs_rate
				else {}
			)
			data.billing_rate = flt(data.billing_rate) or flt(rate.get("billing_rate"))
			data.costing_rate = flt(data.costing_rate) or flt(rate.get("costing_rate"))

			data.billing_amount = data.billing_rate * flt(data.billing_hours)
			data.costing_amount = data.costing_rate * flt(data.hours)

			exchange_rate = flt(self.get("exchange_rate")) or 1.0
			data.base_billing_rate = flt(
				data.billing_rate * exchange_rate, data.precision("base_billing_rate")
			)
			data.base_costing_rate = flt(
				data.costing_rate * exchange_rate, data.precision("base_costing_rate")
			)
			data.base_billing_amount = flt(
				data.billing_amount * exchange_rate, data.precision("base_billing_amount")
			)
			data.base_costing_amount = flt(
				data.costing_amount * exchange_rate, data.precision("base_costing_amount")
			)

	def update_time_rates(self, ts_detail):
		if not ts_detail.is_billable:
			ts_detail.billing_rate = 0.0


def get_values_used_in_totals(time_log: Document | None) -> tuple | None:
	"""The values of a time log that Task and Project totals use, unrounded so that any change counts."""
	if not time_log:
		return None

	return (
		time_log.task or None,
		time_log.project or None,
		get_datetime(time_log.from_time) if time_log.from_time else None,
		get_datetime(time_log.to_time) if time_log.to_time else None,
		*(
			flt(time_log.get(fieldname))
			for fieldname in (
				"hours",
				"costing_amount",
				"billing_amount",
				"base_costing_amount",
				"base_billing_amount",
			)
		),
		cint(time_log.completed),
	)


def _require_permission(doctype: str, name: str, ptype: str = "read") -> None:
	if not frappe.has_permission(doctype, ptype, doc=cstr(name)):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist()
def get_activity_cost(employee=None, activity_type=None, currency=None):
	"""Default costing/billing rates of the GM Project Activity Type (employee and currency are ignored)."""
	if not frappe.has_permission("GM Timesheet", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	activity_type = cstr(activity_type)
	if not activity_type:
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if not frappe.has_permission(
		"GM Project Activity Type", "select", doc=activity_type
	) and not frappe.has_permission("GM Project Activity Type", "read", doc=activity_type):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return _get_activity_cost(activity_type)


def _get_activity_cost(activity_type=None):
	rate = frappe.db.get_values(
		"GM Project Activity Type",
		{"name": activity_type},
		["costing_rate", "billing_rate"],
		as_dict=True,
	)
	return rate[0] if rate else {}


@frappe.whitelist()
def get_events(start, end, filters=None):
	"""Returns events for Gantt / Calendar view rendering.
	:param start: Start date-time.
	:param end: End date-time.
	:param filters: Filters (JSON).
	"""
	filters = json.loads(filters)
	from frappe.desk.calendar import get_event_conditions

	conditions = get_event_conditions("GM Timesheet", filters)

	return frappe.db.sql(
		"""select `tabGM Timesheet Detail`.name as name,
			`tabGM Timesheet Detail`.docstatus as status, `tabGM Timesheet Detail`.parent as parent,
			from_time as start_date, hours, activity_type,
			`tabGM Timesheet Detail`.project, to_time as end_date,
			CONCAT(`tabGM Timesheet Detail`.parent, ' (', ROUND(hours,2),' hrs)') as title
		from `tabGM Timesheet Detail`, `tabGM Timesheet`
		where `tabGM Timesheet Detail`.parent = `tabGM Timesheet`.name
			and `tabGM Timesheet`.docstatus < 2
			and (from_time <= %(end)s and to_time >= %(start)s) {conditions} {match_cond}
		""".format(conditions=conditions, match_cond=get_match_cond("GM Timesheet")),
		{"start": start, "end": end},
		as_dict=True,
		update={"allDay": 0},
	)

