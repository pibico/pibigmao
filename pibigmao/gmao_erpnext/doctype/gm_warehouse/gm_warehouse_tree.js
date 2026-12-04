frappe.treeview_settings["GM Warehouse"] = {
	get_tree_nodes: "pibigmao.gmao_erpnext.doctype.gm_warehouse.gm_warehouse.get_children",
	add_tree_node: "pibigmao.gmao_erpnext.doctype.gm_warehouse.gm_warehouse.add_node",
	get_tree_root: false,
	root_label: "Warehouses",
	filters: [
		{
			fieldname: "company",
			fieldtype: "Link",
			options: "GM Company",
			label: __("Company"),
		},
	],
	fields: [
		{ fieldtype: "Data", fieldname: "warehouse_name", label: __("New Warehouse Name"), reqd: true },
		{
			fieldtype: "Check",
			fieldname: "is_group",
			label: __("Is Group"),
			description: __("Child nodes can be only created under 'Group' type nodes"),
		},
	],
	ignore_fields: ["parent_warehouse"],
};
