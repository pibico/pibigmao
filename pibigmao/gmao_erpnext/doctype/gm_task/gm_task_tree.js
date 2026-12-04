frappe.provide("frappe.treeview_settings");

frappe.treeview_settings["GM Task"] = {
	get_tree_nodes: "pibigmao.gmao_erpnext.doctype.gm_task.gm_task.get_children",
	add_tree_node: "pibigmao.gmao_erpnext.doctype.gm_task.gm_task.add_node",
	filters: [
		{
			fieldname: "project",
			fieldtype: "Link",
			options: "GM Project",
			label: __("Project"),
		},
		{
			fieldname: "task",
			fieldtype: "Link",
			options: "GM Task",
			label: __("Task"),
			get_query: function () {
				var me = frappe.treeview_settings["GM Task"];
				var project = me.page.fields_dict.project.get_value();
				var args = [["GM Task", "is_group", "=", 1]];
				if (project) {
					args.push(["GM Task", "project", "=", project]);
				}
				return {
					filters: args,
				};
			},
		},
	],
	breadcrumb: "GMAO ERPNext",
	get_tree_root: false,
	root_label: "All Tasks",
	ignore_fields: ["parent_task"],
	onload: function (me) {
		frappe.treeview_settings["GM Task"].page = {};
		$.extend(frappe.treeview_settings["GM Task"].page, me.page);
		me.make_tree();
	},
	toolbar: [
		{
			label: __("Add Multiple"),
			condition: function (node) {
				return node.expandable;
			},
			click: function (node) {
				this.data = [];
				const dialog = new frappe.ui.Dialog({
					title: __("Add Multiple Tasks"),
					fields: [
						{
							fieldname: "multiple_tasks",
							fieldtype: "Table",
							in_place_edit: true,
							data: this.data,
							get_data: () => {
								return this.data;
							},
							fields: [
								{
									fieldtype: "Data",
									fieldname: "subject",
									in_list_view: 1,
									reqd: 1,
									label: __("Subject"),
								},
							],
						},
					],
					primary_action: function (values) {
						dialog.hide();
						return frappe.call({
							method: "pibigmao.gmao_erpnext.doctype.gm_task.gm_task.add_multiple_tasks",
							args: {
								data: values.multiple_tasks,
								parent: node.data.value,
								project:
									frappe.treeview_settings["GM Task"].page.fields_dict.project.get_value(),
							},
							callback: function () {},
						});
					},
					primary_action_label: __("Create"),
				});
				dialog.show();
			},
		},
	],
	extend_toolbar: true,
};
