frappe.ui.form.on("GM Project Activity Type", {
	onload: function (frm) {
		frm.set_currency_labels(
			["billing_rate", "costing_rate"],
			frappe.defaults.get_global_default("currency")
		);
	},
});
