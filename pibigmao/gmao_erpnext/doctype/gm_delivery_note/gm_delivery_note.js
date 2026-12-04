// Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
// License: GNU General Public License v3. See license.txt

frappe.ui.form.on("GM Delivery Note", {
	setup: function (frm) {
		frm.add_fetch("customer", "tax_id", "tax_id");
	},

	onload: function (frm) {
		frm.trigger("toggle_posting_date_time");
	},

	set_posting_time: function (frm) {
		frm.trigger("toggle_posting_date_time");
	},

	toggle_posting_date_time: function (frm) {
		if (frm.doc.docstatus === 0) {
			frm.toggle_enable(["posting_date", "posting_time"], cint(frm.doc.set_posting_time));
		}
	},

	refresh: function (frm) {
		frm.trigger("toggle_posting_date_time");

		if (frm.doc.docstatus === 1 && frm.has_perm("submit")) {
			if (frm.doc.status !== "Closed") {
				frm.add_custom_button(
					__("Close"),
					function () {
						frm.events.update_status(frm, "Closed");
					},
					__("Status")
				);
			} else {
				frm.add_custom_button(
					__("Reopen"),
					function () {
						frm.events.update_status(frm, "Submitted");
					},
					__("Status")
				);
			}
		}
	},

	update_status: function (frm, status) {
		frappe.ui.form.is_saving = true;
		frappe.call({
			method: "pibigmao.gmao_erpnext.doctype.gm_delivery_note.gm_delivery_note.update_delivery_note_status",
			args: { docname: frm.doc.name, status: status },
			callback: function (r) {
				if (!r.exc) frm.reload_doc();
			},
			always: function () {
				frappe.ui.form.is_saving = false;
			},
		});
	},
});

frappe.tour["GM Delivery Note"] = [
	{
		fieldname: "customer",
		title: __("Customer"),
		description: __("This field is used to set the 'Customer'."),
	},
	{
		fieldname: "set_posting_time",
		title: __("Edit Posting Date and Time"),
		description: __("This option can be checked to edit the 'Posting Date' and 'Posting Time' fields."),
	},
];
