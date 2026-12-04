frappe.views.calendar["GM Timesheet"] = {
	field_map: {
		start: "start_date",
		end: "end_date",
		name: "parent",
		id: "name",
		allDay: "allDay",
		child_name: "name",
		title: "title",
	},
	style_map: {
		0: "info",
		1: "standard",
		2: "danger",
	},
	gantt: true,
	filters: [
		{
			fieldtype: "Link",
			fieldname: "project",
			options: "GM Project",
			label: __("Project"),
		},
		{
			fieldtype: "Link",
			fieldname: "employee",
			options: "GM Employee",
			label: __("Employee"),
		},
	],
	get_events_method: "pibigmao.gmao_erpnext.doctype.gm_timesheet.gm_timesheet.get_events",
};
