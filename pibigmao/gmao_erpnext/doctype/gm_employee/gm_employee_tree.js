frappe.treeview_settings["GM Employee"] = {
	get_tree_nodes: "pibigmao.gmao_erpnext.doctype.gm_employee.gm_employee.get_children",
	filters: [
		{
			fieldname: "company",
			fieldtype: "Link",
			options: "GM Company",
			label: __("Company"),
		},
	],
	root_label: "All Companies",
	breadcrumb: "GMAO ERPNext",
	disable_add_node: true,
	get_tree_root: false,
	toolbar: [
		{ toggle_btn: true },
		{
			label: __("Edit"),
			condition: function (node) {
				return !node.is_root;
			},
			click: function (node) {
				frappe.set_route("Form", "GM Employee", node.data.value);
			},
		},
	],
	menu_items: [
		{
			label: __("New Employee"),
			action: function () {
				frappe.new_doc("GM Employee", true);
			},
			condition: 'frappe.boot.user.can_create.indexOf("GM Employee") !== -1',
		},
	],
};
